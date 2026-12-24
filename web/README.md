# Website

The Next.js website for the security check-up. It has the approved design's components, the Welcome page, and the "page not found" and error pages. Sign-in, the API and the check-up come in later pull requests, so "Start the check-up" and "Sign in" lead to the "page not found" page for now.

## Run it

You need Node.js 22 (22.22.2 or newer) or Node.js 24 (24.15 or newer).

```sh
cd web
npm ci
npm run dev
```

Open http://localhost:3100. Two more pages exist only under `npm run dev`:

- `/dev/components` shows every component in its states, with made-up data.
- `/dev/error` fails on purpose, to show the error page.

Their files end in `page.dev.tsx`, which a production build ignores.

## Check it

```sh
npm ci
npm run lint
npm run typecheck
npm test
npm run build
npx playwright install chromium   # add --with-deps on a Linux CI machine
npm run test:browser
```

`npm run test:browser` builds the site, then starts it on ports 3181 (production) and 3182 (development). It checks accessibility with axe, keyboard use, page width at 320, 390, 768 and 1280px, and the security headers. Screenshots go to `test-results/`.

GitHub runs all of these on every pull request and every push to `main` (`.github/workflows/web.yml`). If a browser test fails there, the run keeps the screenshots for 5 days as `browser-test-results`.

To run the production build yourself: `npm run build`, then `npm start`.

## Where things are

| Path | What it holds |
|---|---|
| `src/app/` | Pages |
| `src/components/` | Components, each with its own CSS file |
| `src/styles/tokens.css` | Colours, spacing and type sizes from [the design spec](../docs/design/spec.md) |
| `src/styles/global.css` | Base styles |
| `src/fonts/` | Public Sans and its licence |
| `src/proxy.ts` | Content security policy, made fresh for each request |
| `next.config.ts` | The other security headers |

The root `.gitignore` ignores folders named `lib`, `build`, `dist`, `out`, `var`, `bin`, `scripts` and `local`, so don't use those names here.

## Choices

- **npm** comes with Node.js, so there is nothing extra to install. Package install scripts are off (`.npmrc`).
- **Plain CSS files**, with no styling library.
- **No outside requests** from pages. The font is served from here, and Next.js telemetry and upgrade checks are off.
- **Pages are made per request**, because the security policy needs a new nonce each time.
- **HTTPS headers** such as `Strict-Transport-Security` belong to whatever serves the site over HTTPS. They aren't set here.
- **`form-action 'self'`** can block a form whose reply redirects to Keycloak. Sign-in should use a link or allow Keycloak's address in `src/content-security-policy.ts`.
- **TypeScript 6**, because the lint tools don't support 7 yet.
