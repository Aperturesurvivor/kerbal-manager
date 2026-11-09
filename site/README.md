# Vector download page

This static page requires no build tools. The source lives here in the private Vector repository. Use a separate folder to stage the files for preview or hosting.

1. Copy `index.html`, `styles.css`, and `assets/` into the staging folder.
2. Create `downloads/` and add the signed `Vector-0.1.0-alpha.2-macos-arm64.dmg` and its `SHA256SUMS` from the approved release folder. Run `shasum -a 256 -c SHA256SUMS` in `downloads/` to verify the staged bytes.
3. Run `python3 -m http.server 8917 --bind 127.0.0.1 --directory /path/to/staging` and open `http://127.0.0.1:8917/` on that Mac.

Stage only those public site files and the verified binary/checksum when preparing a public host. If the site is hosted below a path prefix, use its trailing-slash URL. Update the version, compatibility, both download links, and release notes together when a new installer replaces this one.

The rocket mark comes from Vector. The orbital illustration was generated for this page.
