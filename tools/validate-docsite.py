#!/usr/bin/env python3
"""Validate the public source and a real DocFX project-site build; Python stdlib only."""
import argparse
import concurrent.futures
from collections import Counter
import hashlib
import html
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import tempfile
import sys
import time
import urllib.error
from email.utils import parsedate_to_datetime
from datetime import datetime, timezone
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zlib
import zipfile

BASE = '/MWTech.Documentation/'
ORIGIN = 'https://waseem852.github.io'
SOURCE_ROOTS = {'docs', 'api', 'assets', 'catalogue', 'templates', 'tools', '.github', 'samples', 'legal'}
ROOT_FILES = {'AGENTS.md', 'PROJECT_CONTEXT.md', 'HANDOVER.md', 'README.md', 'LICENSE',
              'NOTICE', 'NOTICE.md', 'THIRD-PARTY-NOTICES.md', 'index.md', 'toc.yml', 'docfx.json',
              'global.json', 'dotnet-tools.json', 'NuGet.Config', '.gitignore', '.gitattributes'}
SOURCE_EXTENSIONS = {'docs': {'.md', '.yml', '.json'}, 'api': {'.md', '.yml'},
                     'assets': {'.png'}, 'catalogue': {'.json'}, 'templates': {'.css', '.html', '.js', '.json'},
                     'tools': {'.py', '.cs', '.csproj', '.json', '.md', '.ps1'},
                     'samples': {'.cs', '.csproj', '.json', '.md', '.config', '.props', '.targets', '.razor', '.js'},
                     '.github': {'.yml', '.yaml'}, 'legal': {'.txt', '.md', '.json', ''}}
TEXT_SUFFIXES = {'', '.md', '.html', '.htm', '.json', '.js', '.css', '.yml', '.yaml', '.xml', '.txt', '.config', '.cs', '.py', '.razor', '.csproj', '.props', '.targets', '.ps1', '.map'}
# Match sensitive content without keeping any real credentials or private hostnames here.
PRIVATE = [
    ('workstation-path', re.compile(r'(?i)(?:(?<![A-Za-z0-9_-])[a-z]:[\\/]+(?=[A-Za-z0-9_.~-])|file://|(?<![A-Za-z0-9])/(?:Users|home)/)[^\s<>]+')),
    ('private-evidence', re.compile(r'(?i)private[-_]evidence|AssuranceReports|rollout_summaries')),
    ('private-network', re.compile(r'(?i)https?://(?:localhost|127[.]|10[.]|192[.]168[.]|172[.](?:1[6-9]|2\d|3[01])[.]|[^/\s]+[.](?:local|internal)(?:[:/]|$))')),
    ('credential', re.compile(r'(?i)-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|\bgh[pousr]_[A-Za-z0-9]{20,}|\bgithub_pat_[A-Za-z0-9_]{20,}|\bAKIA[A-Z0-9]{16}|AccountKey\s*=\s*[^;\s]+|(?:password|client_secret|api_key|access_token)\s*[=:]\s*["\']?(?!<|\{|YOUR_|example|placeholder|REDACTED)[A-Za-z0-9+/=_-]{12,}')),
]

class Page(HTMLParser):
    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.links, self.ids, self.text = [], set(), []
        self.feed(text)
    def handle_data(self, data):
        self.text.append(data)
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        for key in ('id', 'name'):
            if attrs.get(key):
                self.ids.add(attrs[key])
        for key in ('href', 'src', 'poster', 'data-src'):
            if attrs.get(key):
                self.links.append(attrs[key])
        if attrs.get('srcset'):
            self.links.extend(part.strip().split()[0] for part in attrs['srcset'].split(',') if part.strip())


def privacy(text):
    if text.lstrip().startswith(('{', '[')):
        try:
            document = json.loads(text)
        except ValueError:
            pass
        else:
            strings = []
            def collect(value):
                if isinstance(value, str):
                    strings.append(value)
                elif isinstance(value, list):
                    for item in value:
                        collect(item)
                elif isinstance(value, dict):
                    for key, item in value.items():
                        strings.append(str(key))
                        if isinstance(item, str):
                            strings.append(f'{key} = {item}')
                        else:
                            collect(item)
            collect(document)
            text = '\n'.join(strings)
    return [name for name, pattern in PRIVATE if pattern.search(text)]


def local_target(root, current, link):
    """Return a local path and fragment, or None for a non-site URI."""
    parts = urllib.parse.urlsplit(html.unescape(link))
    if parts.scheme in ('mailto', 'tel', 'data', 'javascript') or link.startswith(('xref:', '@')):
        return None
    if parts.netloc:
        if parts.netloc != urllib.parse.urlsplit(ORIGIN).netloc:
            return None
        if not parts.path.startswith(BASE):
            raise ValueError('site URL escapes project base path')
    elif parts.scheme:
        raise ValueError('unsupported URI scheme')
    raw = urllib.parse.unquote(parts.path)
    if raw.startswith('/'):
        if not raw.startswith(BASE):
            raise ValueError('root-relative URL escapes project base path')
        target = root / raw[len(BASE):]
    else:
        target = current.parent / raw if raw else current
    target = target.resolve()
    if not target.is_relative_to(root.resolve()):
        raise ValueError('link escapes publication root')
    if target.is_dir():
        target /= 'index.html'
    return target, urllib.parse.unquote(parts.fragment)


def png_info(data):
    """Decode and checksum PNG chunks and scanline bytes, including exact icon content."""
    if data[:8] != b'\x89PNG\r\n\x1a\n':
        raise ValueError('not PNG')
    offset, pixels, dimensions, ended = 8, b'', None, False
    while offset < len(data):
        size = int.from_bytes(data[offset:offset+4], 'big')
        kind, chunk = data[offset+4:offset+8], data[offset+8:offset+8+size]
        crc = data[offset+8+size:offset+12+size]
        if len(crc) != 4 or zlib.crc32(kind + chunk) != int.from_bytes(crc, 'big'):
            raise ValueError('PNG chunk checksum failed')
        if kind == b'IHDR':
            dimensions = (int.from_bytes(chunk[:4], 'big'), int.from_bytes(chunk[4:8], 'big'))
            depth, color, compression, filtering, interlace = chunk[8:13]
        if kind == b'IDAT':
            pixels += chunk
        if kind == b'IEND':
            ended = True
            break
        offset += size + 12
    if not dimensions or not all(dimensions) or not ended:
        raise ValueError('PNG structure incomplete')
    decoded = zlib.decompress(pixels)
    if not decoded:
        raise ValueError('PNG scanlines missing')
    # Exact upstream icons use ordinary noninterlaced PNG; validate every scanline filter.
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}.get(color)
    if channels and interlace == 0:
        stride = (dimensions[0] * channels * depth + 7) // 8 + 1
        if len(decoded) != stride * dimensions[1] or any(decoded[i] > 4 for i in range(0, len(decoded), stride)):
            raise ValueError('PNG scanline data invalid')
    return {'width': dimensions[0], 'height': dimensions[1], 'sha256': hashlib.sha256(data).hexdigest()}


def inspect_exports(source, errors):
    before = len(errors)
    result = {'passed': False, 'filesChecked': 0}
    manifest = source / 'catalogue/package-export-provenance.json'
    try:
        if not manifest.resolve().is_relative_to(source.resolve()):
            raise ValueError('export manifest escapes publication root')
        with manifest.open('rb') as stream:
            data = stream.read(2 * 1024 * 1024 + 1)
        if len(data) > 2 * 1024 * 1024:
            raise ValueError('export manifest exceeds validation bound')
        rows = json.loads(data)['files']
        if not isinstance(rows, list) or len(rows) != 158:
            raise ValueError('export manifest requires exactly 158 scoped entries')
    except (OSError, ValueError, KeyError, TypeError) as exc:
        errors.append({'check': 'export-manifest', 'error': str(exc)})
        return result
    targets, seen = [], set()
    for row in rows:
        raw = row.get('public_path') if isinstance(row, dict) else None
        digest = row.get('output_sha256') if isinstance(row, dict) else None
        if (not isinstance(raw, str) or not raw or len(raw) > 1024 or
                ':' in raw or '\\' in raw or '\0' in raw or
                any(part in {'', '.', '..'} for part in raw.split('/'))):
            errors.append({'check': 'export-path-escape'})
            continue
        target = (source / raw).resolve()
        if not target.is_relative_to(source.resolve()):
            errors.append({'check': 'export-path-escape', 'file': raw})
        elif raw in seen or not isinstance(digest, str) or not re.fullmatch(r'[0-9A-Fa-f]{64}', digest):
            errors.append({'check': 'export-entry', 'file': raw})
        else:
            seen.add(raw)
            targets.append((raw, target, digest.lower()))
    # Preflight the entire manifest before reading any exported file contents.
    if len(errors) != before:
        return result
    for raw, target, digest in targets:
        try:
            if not target.is_file():
                errors.append({'check': 'export-missing-file', 'file': raw})
                continue
            with target.open('rb') as stream:
                data = stream.read(20 * 1024 * 1024 + 1)
            if len(data) > 20 * 1024 * 1024:
                errors.append({'check': 'export-file-bound', 'file': raw})
                continue
            actual = hashlib.sha256(data).hexdigest()
            result['filesChecked'] += 1
            if actual != digest:
                errors.append({'check': 'export-output-hash', 'file': raw, 'expected': digest, 'actual': actual})
        except OSError as exc:
            errors.append({'check': 'export-file-read', 'file': raw, 'error': str(exc)})
    result['passed'] = len(errors) == before
    return result


def self_test():
    with tempfile.TemporaryDirectory(prefix='docsite-validator-') as temp:
        root = Path(temp)
        page = root / 'index.html'
        page.write_text('<a href="missing.html">broken</a>', encoding='utf-8')
        target, _ = local_target(root, page, Page(page.read_text()).links[0])
        assert not target.exists(), 'broken-link negative fixture was accepted'
        link_errors = []
        inspect_site(root, link_errors)
        assert any(item['check'] == 'broken-link' for item in link_errors), 'site validator missed broken-link fixture'
        assert privacy('C:' + '\\' + 'fixture\\secret.md'), 'private-path negative fixture was accepted'
        assert not privacy('https://www.nuget.org/packages/Fixture/1.0.0'), 'public URL misclassified as private path'
        assert not privacy('/v1.0/users/{mailbox}/sendMail'), 'Graph API endpoint misclassified as workstation path'
        assert not privacy('r:/[%p]/.test(y);x:/^x/'), 'JavaScript regex misclassified as workstation path'
        assert not privacy(r'/[A-Z_a-z:\u00C0-\u00D6]*/'), 'XML identifier regex misclassified as workstation path'
        assert not privacy(json.dumps({'sourcesContent': ['A:' + '\n *']})), 'JSON newline escape misclassified as drive path'
        assert privacy(json.dumps({'path': 'C:' + '\\' + 'fixture\\private.json'})), 'JSON workstation path fixture was accepted'
        assert privacy('/' + 'home/fixture/project/file.json'), 'Unix workstation path fixture was accepted'
        assert not exact_version({'id': 'Fixture', 'version': '1.0.0'}, {'id': 'Fixture', 'version': '1.0.1'}), 'wrong-version negative fixture was accepted'
        assert exact_version({'id': 'Fixture', 'version': '1.0.0'}, {'id': 'Fixture', 'version': '1.0.0'})
        try:
            local_target(root, page, '/index.html')
        except ValueError:
            pass
        else:
            raise AssertionError('invalid base-path fixture was accepted')
        page.write_text('<a href="#valid">ok</a><h1 id="valid">Title</h1>', encoding='utf-8')
        assert 'valid' in Page(page.read_text()).ids
        previous = root / 'prior-documentation.json'
        url = 'https://learn.microsoft.com/fixture'
        previous.write_text(json.dumps({'external': [{'url': url, 'ok': True, 'status': 200}]}), encoding='utf-8')
        assert qualify_documentation([url], previous, root)['status'] == 'passed', 'successful prior documentation result was not reused'
        publication = root / 'export-fixture'
        (publication / 'catalogue').mkdir(parents=True)
        exported = publication / 'published.txt'
        exported.write_bytes(b'original\r\n')
        row = {'public_path': 'published.txt', 'output_sha256': hashlib.sha256(exported.read_bytes()).hexdigest()}
        fixture_rows = [row]
        for number in range(157):
            fixture_file = publication / f'unchanged-{number}.txt'
            fixture_file.write_bytes(b'unchanged')
            fixture_rows.append({'public_path': fixture_file.name, 'output_sha256': hashlib.sha256(b'unchanged').hexdigest()})
        manifest = publication / 'catalogue/package-export-provenance.json'
        manifest.write_text(json.dumps({'files': fixture_rows}), encoding='utf-8')
        assert inspect_exports(publication, [])['passed'], 'unchanged export fixture rejected'
        exported.write_bytes(b'original\n')
        export_errors = []
        inspect_exports(publication, export_errors)
        assert any(item['check'] == 'export-output-hash' for item in export_errors), 'EOL-only export tamper accepted'
        exported.unlink()
        export_errors = []
        inspect_exports(publication, export_errors)
        assert any(item['check'] == 'export-missing-file' for item in export_errors), 'missing export accepted'
        outside = root / 'outside-export.txt'
        outside.write_bytes(b'outside fixture')
        fixture_rows[0] = {'public_path': '../outside-export.txt', 'output_sha256': hashlib.sha256(outside.read_bytes()).hexdigest()}
        manifest.write_text(json.dumps({'files': fixture_rows}), encoding='utf-8')
        export_errors = []
        assert inspect_exports(publication, export_errors)['filesChecked'] == 0
        assert any(item['check'] == 'export-path-escape' for item in export_errors), 'matching outside-root export accepted'
    return ['broken-link', 'private-path', 'wrong-version', 'project-base-path', 'valid-fragment', 'prior-documentation-reuse', 'export-eol-tamper', 'export-missing-file', 'export-path-escape']


def anonymous_get(url):
    request = urllib.request.Request(url, headers={'User-Agent': 'MWTech-Documentation-Validator/1.0'})
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            result = {'url': url, 'status': response.status, 'finalUrl': response.url, 'ok': response.status == 200}
            if urllib.parse.urlsplit(url).path.endswith('.png'):
                data = response.read(20 * 1024 * 1024 + 1)
                if len(data) > 20 * 1024 * 1024:
                    raise ValueError('branding image exceeds validation bound')
                result['png'] = png_info(data)
                if result['png']['width'] != 512 or result['png']['height'] != 512:
                    raise ValueError('approved branding image is not 512 by 512')
            else:
                response.read(1024)
            return result
    except urllib.error.HTTPError as exc:
        return {'url': url, 'status': exc.code, 'retryAfter': exc.headers.get('Retry-After'), 'ok': False, 'error': type(exc).__name__ + ': ' + str(exc)}
    except Exception as exc:
        return {'url': url, 'ok': False, 'error': type(exc).__name__ + ': ' + str(exc)}


def qualify_documentation(urls, prior_path, report_dir):
    previous = {}
    if prior_path:
        prior = json.loads(prior_path.read_text(encoding='utf-8-sig'))
        prior_results = prior.get('officialDocumentation', {}).get('results', []) or prior.get('external', [])
        previous = {item['url']: item for item in prior_results}
    pending = [url for url in urls if url not in previous or previous[url].get('status') == 429 or '429' in previous[url].get('error', '')]
    results = [previous[url] for url in urls if url not in pending]
    deadline = time.monotonic() + 600
    if any(url in previous for url in pending):
        time.sleep(60)
    report_dir.mkdir(parents=True, exist_ok=True)
    for number, url in enumerate(pending):
        if time.monotonic() + 15 > deadline:
            results.extend({'url': remaining, 'ok': False, 'blocked': True, 'error': 'Documentation qualification time budget exhausted'} for remaining in pending[number:])
            break
        item = anonymous_get(url)
        if item.get('status') == 429:
            wait = 60
            retry_after = item.get('retryAfter')
            if retry_after:
                try:
                    wait = max(wait, int(retry_after))
                except ValueError:
                    wait = max(wait, (parsedate_to_datetime(retry_after) - datetime.now(timezone.utc)).total_seconds())
            if time.monotonic() + wait + 15 <= deadline:
                time.sleep(wait)
                item = anonymous_get(url)
        results.append(item)
        if item.get('status') == 429:
            results.extend({'url': remaining, 'status': 429, 'ok': False, 'blocked': True, 'error': 'Upstream throttling remained after respected cooldown'} for remaining in pending[number+1:])
            break
        if number % 10 == 0:
            (report_dir / 'documentation-progress.json').write_text(json.dumps({'completed': len(results), 'total': len(urls), 'results': results}, indent=2) + '\n', encoding='utf-8')
            print(json.dumps({'documentationCompleted': len(results), 'documentationTotal': len(urls)}), flush=True)
        time.sleep(min(2, max(0, deadline - time.monotonic())))
    blocked = any(item.get('status') == 429 or item.get('blocked') for item in results)
    failed = any(not item['ok'] and item.get('status') != 429 and not item.get('blocked') for item in results)
    return {'status': 'failed' if failed else 'blocked' if blocked else 'passed', 'results': results}


def inspect_source(source, errors):
    files = []
    for path in sorted(source.rglob('*')):
        rel = path.relative_to(source)
        if any(part in {'.git', '_site', 'obj', 'bin', '__pycache__'} for part in rel.parts):
            continue
        if not path.is_file():
            continue
        if rel.parts[0] not in SOURCE_ROOTS and str(rel).replace('\\', '/') not in ROOT_FILES:
            errors.append({'check': 'source-allowlist', 'file': rel.as_posix()})
        legal_text = rel.parts[0] == 'legal' and path.name.endswith(('-LICENSE', '-NOTICE'))
        if rel.parts[0] in SOURCE_EXTENSIONS and path.suffix.lower() not in SOURCE_EXTENSIONS[rel.parts[0]] and not legal_text:
            errors.append({'check': 'source-extension-allowlist', 'file': rel.as_posix()})
        if path.suffix.lower() in {'.nupkg', '.dll', '.pdb', '.exe', '.zip'}:
            errors.append({'check': 'public-binary', 'file': rel.as_posix()})
        files.append(path)
        # Validator policy contains detection patterns. It is tooling, not published page content.
        if path.suffix.lower() not in TEXT_SUFFIXES and not legal_text:
            continue
        text = path.read_text(encoding='utf-8-sig', errors='replace')
        if rel.as_posix() == 'tools/validate-docsite.py':
            text = text[:text.index('PRIVATE = [')] + text[text.index('class Page'): ]
        for finding in privacy(text):
            errors.append({'check': finding, 'file': rel.as_posix()})
    return files


def inspect_site(site, errors):
    pages = {path.resolve(): Page(path.read_text(encoding='utf-8', errors='replace')) for path in site.rglob('*.html')}
    external, checked = set(), 0
    for path in sorted(site.rglob('*')):
        if path.is_file() and (path.suffix.lower() in TEXT_SUFFIXES or (path.relative_to(site).parts[0] == 'legal' and path.name.endswith(('-LICENSE', '-NOTICE')))):
            for finding in privacy(path.read_text(encoding='utf-8-sig', errors='replace')):
                errors.append({'check': finding, 'file': path.relative_to(site).as_posix()})
    for stylesheet in site.rglob('*.css'):
        css = stylesheet.read_text(encoding='utf-8', errors='replace')
        for link in re.findall(r'url\(\s*["\']?([^\s)"\']+)', css):
            try:
                target = local_target(site, stylesheet, link)
                if target:
                    checked += 1
                    if not target[0].is_file():
                        errors.append({'check': 'css-resource-link', 'file': stylesheet.relative_to(site).as_posix(), 'link': link})
            except ValueError as exc:
                errors.append({'check': 'css-resource-link', 'file': stylesheet.relative_to(site).as_posix(), 'link': link, 'error': str(exc)})
    for path, page in pages.items():
        for link in page.links:
            if urllib.parse.urlsplit(link).netloc:
                external.add(link)
            try:
                resolved = local_target(site, path, link)
                if resolved is None:
                    continue
                target, fragment = resolved
                checked += 1
                if not target.is_file():
                    errors.append({'check': 'broken-link', 'file': path.relative_to(site).as_posix(), 'link': link})
                elif fragment and target in pages and fragment not in pages[target].ids:
                    errors.append({'check': 'broken-fragment', 'file': path.relative_to(site).as_posix(), 'link': link})
            except ValueError as exc:
                errors.append({'check': 'invalid-link', 'file': path.relative_to(site).as_posix(), 'link': link, 'error': str(exc)})
    for expected in ('index.html', 'toc.html', 'index.json', 'public/search-worker.min.js', 'sitemap.xml'):
        if not (site / expected).is_file():
            errors.append({'check': 'missing-site-asset', 'file': expected})
    if (site / 'sitemap.xml').is_file():
        try:
            locations = [item.text for item in ET.parse(site / 'sitemap.xml').iter() if item.tag.endswith('}loc') or item.tag == 'loc']
            if not locations:
                raise ValueError('sitemap has no locations')
            for url in locations:
                target = local_target(site, site / 'index.html', url)
                if not url.startswith(ORIGIN + BASE) or target is None or not target[0].is_file():
                    errors.append({'check': 'sitemap-location', 'link': url})
        except (ET.ParseError, ValueError) as exc:
            errors.append({'check': 'sitemap', 'error': str(exc)})
    return {'htmlPages': len(pages), 'localReferencesChecked': checked}, external


def inspect_source_links(source, site, files, errors):
    for path in files:
        rel = path.relative_to(source)
        if rel.parts[0] not in {'docs', 'api'} and rel.as_posix() not in {'index.md', 'toc.yml', 'samples/README.md'}:
            continue
        if path.suffix not in {'.md', '.yml'}:
            continue
        text = path.read_text(encoding='utf-8-sig')
        text = re.sub(r'```.*?```|~~~.*?~~~', '', text, flags=re.S)
        links = re.findall(r'!?\[[^\]]*\]\(([^)\s]+)(?:\s+[^)]*)?\)', text) if path.suffix == '.md' else []
        links += re.findall(r'^\s*href:\s*["\']?([^\s"\']+)', text, flags=re.M)
        if path.suffix == '.md':
            links += [url for _, url in re.findall(r'^\s*\[([^\]]+)\]:\s*(\S+)', text, flags=re.M)]
        for link in links:
            if link.startswith(('http:', 'https:', 'mailto:', 'xref:', '@', '#')):
                continue
            try:
                parts = urllib.parse.urlsplit(link)
                # Root-relative links are validated using the generated project root.
                if parts.path.startswith('/') or parts.path.endswith('.html'):
                    target = local_target(site, site / rel.with_suffix('.html'), link)
                else:
                    destination = (path.parent / urllib.parse.unquote(parts.path)).resolve()
                    if not destination.is_relative_to(source) or not destination.exists():
                        errors.append({'check': 'source-link', 'file': rel.as_posix(), 'link': link})
                    target = None
                if target and not target[0].is_file():
                    errors.append({'check': 'source-link', 'file': rel.as_posix(), 'link': link})
            except ValueError as exc:
                errors.append({'check': 'source-link', 'file': rel.as_posix(), 'link': link, 'error': str(exc)})
    expected_nav = ['index.html', 'docs/getting-started.html', 'docs/packages/index.html',
                    'docs/guides/index.html', 'api/index.html', 'docs/migration/index.html',
                    'docs/releases/index.html', 'docs/security.html', 'docs/support.html', 'docs/about.html']
    toc_path = site / 'toc.html'
    nav_links = Page(toc_path.read_text(encoding='utf-8')).links if toc_path.is_file() else []
    nav_destinations = set()
    for link in nav_links:
        try:
            target = local_target(site, toc_path, link)
            if target:
                nav_destinations.add(target[0].relative_to(site).as_posix())
        except ValueError:
            pass
    for destination in expected_nav:
        if destination not in nav_destinations or not (site / destination).is_file():
            errors.append({'check': 'main-navigation', 'file': destination})
    search = site / 'index.json'
    if search.is_file():
        try:
            index = json.loads(search.read_text(encoding='utf-8-sig'))
            if not index:
                raise ValueError('empty search index')
            for key, value in index.items():
                link = value.get('href', key) if isinstance(value, dict) else key
                target = local_target(site, site / 'index.html', link)
                if target and not target[0].is_file():
                    errors.append({'check': 'search-index-link', 'link': link})
        except (ValueError, AttributeError) as exc:
            errors.append({'check': 'search-index', 'error': str(exc)})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=Path('.'))
    parser.add_argument('--site', type=Path, default=Path('_site'))
    parser.add_argument('--report-dir', type=Path, required=True, help='Private detailed evidence directory')
    parser.add_argument('--public-report-dir', type=Path)
    parser.add_argument('--catalogue', type=Path, default=Path('catalogue/packages.json'))
    parser.add_argument('--mapping', type=Path)
    parser.add_argument('--package-inputs', type=Path)
    parser.add_argument('--gallery-evidence', type=Path, help='Read-only historical gallery verification JSON')
    parser.add_argument('--external', action='store_true', help='Strict anonymous NuGet and approved-branding checks')
    parser.add_argument('--external-docs', action='store_true', help='Separate bounded official-documentation qualification')
    parser.add_argument('--retry-docs-report', type=Path, help='Reuse prior documentation results and retry only throttled/new URLs')
    parser.add_argument('--self-test', action='store_true')
    args = parser.parse_args()
    tests = self_test()
    if args.self_test:
        print(json.dumps({'passed': tests}))
        return 0
    source, site = args.source.resolve(), args.site.resolve()
    errors = []
    export_result = inspect_exports(source, errors)
    files = inspect_source(source, errors)
    if not site.is_dir():
        errors.append({'check': 'missing-real-build'})
        stats, external = {}, set()
    else:
        stats, external = inspect_site(site, errors)
        inspect_source_links(source, site, files, errors)
    catalogue_result = inspect_catalogue(source, site, args, errors)
    external_results = []
    provider_hosts = {'api.onesignal.com', 'api.sendgrid.com', 'api.eu.sendgrid.com'}
    provider_urls = {url for url in external if urllib.parse.urlsplit(url).hostname in provider_hosts}
    for url in provider_urls:
        endpoint = urllib.parse.urlsplit(url)
        if endpoint.scheme != 'https' or endpoint.username or endpoint.password:
            errors.append({'check': 'provider-operation-url-syntax', 'link': url})
    approved_hosts = {'www.nuget.org', 'nuget.org', 'api.nuget.org', 'raw.githubusercontent.com'}
    documentation_hosts = {'learn.microsoft.com', 'documentation.onesignal.com', 'www.twilio.com', 'github.com'}
    if args.external:
        external.update(catalogue_result.pop('externalUrls', []))
        approved = sorted({urllib.parse.urldefrag(url)[0] for url in external if urllib.parse.urlsplit(url).hostname in approved_hosts})
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            external_results = list(pool.map(anonymous_get, approved))
        for result in external_results:
            if not result['ok']:
                errors.append({'check': 'anonymous-external-link', **result})
    else:
        catalogue_result.pop('externalUrls', None)
    documentation = {'status': 'not-run', 'results': []}
    if args.external_docs:
        urls = sorted({urllib.parse.urldefrag(url)[0] for url in external if urllib.parse.urlsplit(url).hostname in documentation_hosts})
        documentation = qualify_documentation(urls, args.retry_docs_report, args.report_dir)
        for item in documentation['results']:
            if not item['ok'] and item.get('status') != 429 and not item.get('blocked'):
                errors.append({'check': 'official-documentation-link', **item})
    report = {'capturedUtc': datetime.now(timezone.utc).isoformat(), 'command': sys.argv, 'pythonVersion': sys.version,
              'passed': not errors, 'negativeFixtures': tests, 'sourceFiles': len(files), **stats,
              'catalogue': catalogue_result, 'exportBytes': export_result, 'external': external_results, 'officialDocumentation': documentation, 'providerOperationUrlsSyntaxOnly': sorted(provider_urls), 'errors': errors,
              'sourceSha256': {path.relative_to(source).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest() for path in files},
              'artifactSha256': {path.relative_to(site).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest() for path in sorted(site.rglob('*')) if path.is_file()}}
    args.report_dir.mkdir(parents=True, exist_ok=True)
    (args.report_dir / 'validation-results.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    if args.public_report_dir:
        args.public_report_dir.mkdir(parents=True, exist_ok=True)
        safe = {'scope': 'Local DocFX artifact and anonymous NuGet/approved-branding HTTP checks', 'deployedPagesChecked': False,
                'passed': not errors, 'negativeFixtures': tests, 'sourceFiles': len(files), **stats,
                'anonymousExternalLinksChecked': len(external_results),
                'approvedBrandingImagesDecoded': sum('png' in item for item in external_results),
                'providerOperationUrlsSyntaxOnly': len(provider_urls), 'exportBytes': export_result, 'failureCount': len(errors)}
        (args.public_report_dir / '06-link-check-results.json').write_text(json.dumps(safe, indent=2) + '\n', encoding='utf-8')
        (args.public_report_dir / '03-package-catalogue-validation.json').write_text(json.dumps(catalogue_result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'passed': not errors, 'failureCount': len(errors), **stats, 'catalogue': catalogue_result, 'exportBytes': export_result}))
    return 0 if not errors else 1


def exact_version(actual, expected):
    return actual.get('id') == expected.get('id') and actual.get('version') == expected.get('version')


def inspect_catalogue(source, site, args, errors):
    before = len(errors)
    path = source / args.catalogue
    result = {'scope': 'Exact public distributions and local generated destinations', 'passed': False, 'packagesChecked': 0, 'iconsDecoded': 0, 'destinationsChecked': 0, 'galleryAnchorsReconciled': False, 'externalUrls': []}
    if not path.is_file():
        errors.append({'check': 'missing-catalogue'})
        return result
    packages = json.loads(path.read_text(encoding='utf-8-sig')).get('packages', [])
    if len(packages) != 17 or len({item['id'] for item in packages}) != 17:
        errors.append({'check': 'catalogue-package-count'})
    if not args.package_inputs or not args.package_inputs.is_file():
        errors.append({'check': 'missing-independent-package-inputs'})
        return result
    inputs = json.loads(args.package_inputs.read_text(encoding='utf-8-sig'))['packages']
    expected = {item['id']: item for item in inputs}
    if set(expected) != {item['id'] for item in packages}:
        errors.append({'check': 'catalogue-package-identities'})
    archives = {}
    original_links = Counter()
    for package in packages:
        identity = package['id']
        evidence = expected.get(identity)
        if not evidence or not exact_version(package, evidence):
            errors.append({'check': 'wrong-version', 'package': identity})
            continue
        archive_path = Path(evidence['input_path'])
        if hashlib.sha256(archive_path.read_bytes()).hexdigest().lower() != evidence['input_sha256'].lower():
            errors.append({'check': 'input-hash', 'package': identity})
            continue
        with zipfile.ZipFile(archive_path) as archive:
            entries = archive.namelist()
            metadata = ET.fromstring(archive.read(next(name for name in entries if name.endswith('.nuspec'))))
            values = {node.tag.split('}')[-1]: node.text for node in metadata.iter()}
            if not exact_version(package, values):
                errors.append({'check': 'nuspec-identity-version', 'package': identity})
            frameworks = sorted({name.split('/')[1] for name in entries if name.startswith('lib/') and name.endswith('.dll')})
            if sorted(package['target_frameworks']) != frameworks:
                errors.append({'check': 'target-frameworks', 'package': identity})
            icon_path = source / package['icon_path']
            try:
                info = png_info(icon_path.read_bytes())
                result['iconsDecoded'] += 1
                if icon_path.read_bytes() != archive.read(values['icon']):
                    errors.append({'check': 'exact-package-icon', 'package': identity})
            except (OSError, KeyError, ValueError, zlib.error) as exc:
                errors.append({'check': 'icon-decoding', 'package': identity, 'error': str(exc)})
                info = None
            archives[identity] = archive_path
            if identity.startswith('MWTech.Dotnet.'):
                readme = archive.read(values['readme']).decode('utf-8-sig')
                for label, target in re.findall(r'(?<!!)\[([^\]]*)\]\(([^)\s]+)(?:\s+[^)]*)?\)', readme):
                    if not urllib.parse.urlsplit(target).scheme and not target.startswith(('#', '/')):
                        original_links[(identity, label, target)] += 1
        doc = source / package['docs_path']
        if doc.is_dir():
            doc /= 'index.md'
        if not doc.is_file():
            errors.append({'check': 'package-docs', 'package': identity})
        else:
            text = doc.read_text(encoding='utf-8-sig')
            commands = package.get('install_commands', [])
            if isinstance(commands, dict):
                commands = list(commands.values())
            if isinstance(commands, str):
                commands = [commands]
            expected_command = f"dotnet add package {identity} --version {package['version']}"
            if expected_command not in text or expected_command not in commands:
                errors.append({'check': 'versioned-install-command', 'package': identity})
            rendered = site / doc.relative_to(source).with_suffix('.html')
            if not rendered.is_file() or expected_command not in ''.join(Page(rendered.read_text(encoding='utf-8')).text):
                errors.append({'check': 'rendered-versioned-install-command', 'package': identity})
        result['externalUrls'].extend([f"https://www.nuget.org/packages/{identity}/{package['version']}", evidence['public_package_url']])
        if package.get('artwork_url'):
            artwork = package['artwork_url']
            if not (re.match(r'^https://raw[.]githubusercontent[.]com/waseem852/MWTech[.]Branding/[0-9a-f]{40}/assets/nuget/' + re.escape(identity) + r'/icon-512[.]png$', artwork) or artwork == ORIGIN + BASE + package['icon_path']):
                errors.append({'check': 'approved-artwork-url', 'package': identity})
            result['externalUrls'].append(artwork)
        result['packagesChecked'] += 1
    mapping_path = source / (args.mapping or Path('catalogue/r02-g01-documentation-map.json'))
    if not mapping_path.is_file():
        errors.append({'check': 'missing-r02-g01-map'})
    else:
        mappings = json.loads(mapping_path.read_text(encoding='utf-8-sig')).get('mappings', [])
        if len(mappings) != 20:
            errors.append({'check': 'r02-g01-map-count'})
        mapped_links = Counter((item['package_id'], item.get('original_readme_label'), item['original_readme_target']) for item in mappings)
        if mapped_links != original_links:
            errors.append({'check': 'r02-g01-original-readme-occurrences'})
        if args.gallery_evidence:
            gallery = json.loads(args.gallery_evidence.read_text(encoding='utf-8-sig'))
            anchors = Counter((package['id'], package['version'], anchor['label'])
                              for package in gallery['packages']
                              for anchor in package.get('broken_relative_readme_links', [])
                              if anchor.get('rawHref') == '')
            mapped_anchors = Counter((item['package_id'], item['version'], item.get('original_readme_label')) for item in mappings)
            if sum(anchors.values()) != 20 or anchors != mapped_anchors:
                errors.append({'check': 'r02-g01-observed-gallery-anchors'})
            else:
                result['galleryAnchorsReconciled'] = True
        for mapping in mappings:
            identity = mapping['package_id']
            if identity not in expected or mapping['version'] != expected[identity]['version']:
                errors.append({'check': 'r02-g01-version', 'package': identity})
            if identity in archives:
                with zipfile.ZipFile(archives[identity]) as archive:
                    entry = mapping['path_in_package']
                    if entry not in archive.namelist() or hashlib.sha256(archive.read(entry)).hexdigest().lower() != mapping['input_entry_sha256'].lower():
                        errors.append({'check': 'r02-g01-entry-hash', 'package': identity})
            public_path = source / mapping['public_path']
            if public_path.is_dir():
                public_path /= 'index.md'
            if not public_path.is_file():
                errors.append({'check': 'r02-g01-source-destination', 'package': identity})
            try:
                target = local_target(site, site / 'index.html', mapping['public_url'])
                if not mapping['public_url'].startswith(ORIGIN + BASE) or not target or not target[0].is_file():
                    errors.append({'check': 'r02-g01-rendered-destination', 'package': identity})
            except ValueError:
                errors.append({'check': 'r02-g01-base-path', 'package': identity})
            result['destinationsChecked'] += 1
    result['passed'] = len(errors) == before
    return result


if __name__ == '__main__':
    raise SystemExit(main())
