# Offline Mermaid bundle

The app ships the generated bundle and does not need Node.js at runtime.
To rebuild, use Node.js 22.12 or newer in this folder:

```sh
npm ci
npm run build
```

The pinned dependencies are in package-lock.json. esbuild bundles all diagram
modules for Chromium 87, and core-js supplies compatibility polyfills. The build
also preserves the Mermaid license and license notices for bundled packages in
mdviewer/assets/mermaid/. Node modules and build tools are not shipped with the app.
