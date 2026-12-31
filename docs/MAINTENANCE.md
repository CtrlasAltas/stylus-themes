# Stylus theme maintenance standard

Keep a dedicated repository per userstyle. The public catalog links to the stable source and UserStyles.world listing; it does not duplicate theme files or replace their source repositories.

## Repository layout

- `AGENTS.md`: concise maintenance instructions.
- `README.md`: user-facing installation, scope, known limitations and links.
- `CHANGELOG.md` and `LICENSE`: accurate history and original code licensing.
- `docs/ARCHITECTURE.md`: section/feature map, component boundaries and guardrails.
- `docs/TESTING.md`: real-browser and regression checklist.
- `theme-name.user.css`: canonical scoped source (on main only for the stable channel).
- `.github/workflows/validate.yml`: calls the shared workflow at a pinned commit.
- `assets/`: privacy-redacted original screenshots, when available.

## Release hygiene

Create a feature or candidate branch from the latest main. Keep experimental alpha/beta/RC UserCSS off the stable main URL. Test candidates in a local or separate Stylus installation; do not install both simultaneously. Use semantic versions and GitHub prereleases/tags for samples, when applicable. Before stable promotion, test installed Firefox/Stylus appearance, review the exact candidate diff, set stable metadata and confirm update identity/URL. **Stable releases need maintainer approval.** Update the individual README, changelog, release notes and catalog as necessary. Do not silently change a published namespace or update destination, or rewrite old history.

## Shared validation

The dependency-free Python validator checks the required metadata fields, approved GPL-3.0-only license, update URL, semantic version, exact approved document scopes and matching/closed lexical delimiters; optional plain-paste parity is checked for themes with that edition. This is intentionally a structural check, not a complete CSS parser or visual browser test. The tests cover valid and invalid samples. Run:

```sh
python3 tools/test_validator.py
python3 tools/validate_usercss.py path/to/theme.user.css \
  --scopes 'domain:example.com' \
  --update-url 'https://raw.githubusercontent.com/CtrlasAltas/theme/main/theme.user.css' \
  --stable
```

Omit `--stable` when validating a candidate prerelease; use `--paste-file path/to/plain.css` when applicable. Workflows set stable validation on main and PRs targeting main.

Current reusable workflow revision: `1b01874fe0df362ea92b3e83868ce908afdbad7a`. Its validator and checkout action are pinned. It runs with read-only repository permissions and requires no secrets. When improving the validator, test it locally, update its pinned revision in the shared workflow, review the resulting workflow commit, and deliberately bump each theme caller's pinned commit. Verify real Actions results; do not infer them from local tests.

UserCSS scope examples: `domain:chatgpt.com,domain:chat.openai.com` or `url-prefix:https://kick.com/`. Specify the exact approved sites per style. Avoid wildcard/global scopes. The structural checker intentionally accepts only explicit quoted domain and URL-prefix scopes; if a future style needs a different valid scope, extend and test the validator rather than bypassing it.

## New theme checklist

1. Decide name, target domain, license and stable URL. Use fresh code and permissioned assets.
2. Create public repository and documentation; record pre-alpha status until code exists.
3. Add caller workflow referencing the current pinned shared revision. Scope the pre-alpha workflow to changes in the first stylesheet, so docs-only setup isn't misleadingly reported as an installable build.
4. Create an original working stylesheet on a candidate branch, validate, and test.
5. Link the project here; add stable install and UserStyles.world links only after actual publication.
