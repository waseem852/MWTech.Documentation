# About this documentation

MWTech developer documentation provides public onboarding, versioned package guides, scenarios and API reference for independently consumable NuGet packages.

The site is built with pinned DocFX tooling. Package descriptions and API surfaces are checked against exact public distributions; samples are independently authored and compiled against explicit public versions. Generated reference is navigational documentation, not implementation source. Package names, versions, dependencies and license provenance are recorded in the [catalogue](packages/index.md).

The public samples use synthetic data and distinguish safe local execution from compile-only integration. No deployment, live provider, customer acceptance or universal compatibility is implied. Detailed private qualification material is excluded from this repository; a public-safe [qualification summary](assurance/MWD-D01/05-snippet-qualification.json) records the sample scope.

Existing published NuGet README relative anchors remain immutable. This site provides accessible versioned destinations and future-release guidance; ownership of residual gallery-link acceptance remains with the publisher.

Use [support](support.md) for documentation issues and the [security guidance](security.md) before adopting a scenario.
## Licensing and attribution

Independently authored documentation and examples use the [site MIT license](../LICENSE). Package and artwork rights remain separate: the fourteen Dotnet distributions retain MIT metadata, while the three reference distributions retain Apache-2.0. Review each package's license and notices.

The [site notice](../NOTICE) and [modern template attribution](../legal/site/modern/NOTICE.txt) preserve upstream terms, including applicable EPL/MPL source-availability obligations. Original template sources are available through the shipped unmodified source maps and recorded upstream archives. Artwork is not automatically relicensed under the documentation's code license.
