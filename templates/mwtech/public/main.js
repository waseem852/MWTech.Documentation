// Use DocFX modern's native start hook; retain its navigation and theme behavior.
export default {
  start() {
    const main = document.querySelector('main');
    main.id = 'main-content';
    main.tabIndex = -1;
    const skip = document.createElement('a');
    skip.href = '#main-content';
    skip.className = 'mwtech-skip';
    skip.textContent = 'Skip to content';
    document.body.prepend(skip);
    const results = document.getElementById('search-results');
    results.setAttribute('role', 'main');
    results.setAttribute('aria-label', 'Search results');
    results.tabIndex = -1;
    skip.addEventListener('click', () => {
      skip.href = results.getClientRects().length ? '#search-results' : '#main-content';
    });

    const bound = new WeakSet();
    const enhance = () => {
      for (const toggle of document.querySelectorAll('#navbar a[data-bs-toggle="dropdown"]:not([href])')) {
        toggle.setAttribute('role', 'button');
        toggle.tabIndex = 0;
        if (toggle.title) toggle.setAttribute('aria-label', toggle.title);
        if (!bound.has(toggle)) {
          toggle.addEventListener('keydown', event => {
            if (event.key === 'Enter' || event.key === ' ') {
              event.preventDefault();
              toggle.click();
            }
          });
          bound.add(toggle);
        }
      }
      const heading = document.querySelector('#affix h5');
      if (heading) {
        const label = document.createElement('p');
        label.className = heading.className + ' mwtech-affix-label';
        label.textContent = heading.textContent;
        heading.replaceWith(label);
      }
    };
    // Native DocFX renders these controls asynchronously and can rerender them.
    const observer = new MutationObserver(enhance);
    for (const region of document.querySelectorAll('#navbar, #affix')) {
      observer.observe(region, {childList: true, subtree: true});
    }
    enhance();
  }
};
