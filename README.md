# Tadele Bedo Gelete: personal website

A home page (`index.html`), study pages (`studies`), one image folder (`sat`) and one small file of numbers (`numbers.json`). There is nothing to build or install.

## Put it online with GitHub Pages

1. On GitHub, create a new **public** repository named exactly `tadelebedo.github.io`.
2. Choose **Add file**, then **Upload files**. Drag in `index.html`, `numbers.json`, `.nojekyll`, this `README.md` and the whole `sat` folder, then commit. `.nojekyll` is a hidden file; the site also works without it.
3. Open **Settings**, then **Pages**. Set the source to **Deploy from a branch**, branch `main`, folder `/ (root)`, and save.
4. After a minute or two the site opens at https://tadelebedo.github.io/

## Use your own domain later

1. Buy the domain, then type it under **Settings**, **Pages**, **Custom domain**, and follow the DNS steps shown there.
2. In `index.html`, replace `https://tadelebedo.github.io/` with your new address. It appears near the top of the file.
3. When you have an email address at the domain, replace `tadelebedo@gmail.com` in `index.html`.

## What updates by itself

Once the site is on GitHub Pages, it reads these when someone visits (at most once a day per visitor):

- **Articles**, from your ORCID record. Add a new journal article with its DOI to ORCID and it appears on the site.
- **Citations, h-index and "Cited n times"**, from OpenAlex. They can differ a little from Google Scholar, which does not let websites read its numbers.

If OpenAlex is down, or the citations suddenly drop, the site keeps the numbers saved in `index.html`.

**Never put your OpenAlex key in these files.** The site does not need it, and anyone could copy it from a public page.

## Google Search

- `sitemap.xml` and `robots.txt` tell search engines which page to read. If you move to your own domain, change the address in both files too.
- The line `google-site-verification` near the top of `index.html` proves to Google Search Console that the site is yours. Do not remove it.

## Study pages

`studies/` holds one plain-language page for each published study, plus a list of all of them. Each page has its own title, so it can be found by its own topic on Google. To correct a sentence, open that page's `index.html` on GitHub, choose the pencil, edit and commit.

The file with a long name that ends in `.txt` lets Bing and other search engines accept updates from this site. Leave it in place.

## Blog

Posts are written in this repository's **Discussions**, and `.github/workflows/blog.yml` turns them into pages under `blog/` in a minute or two.

- **New post:** open [a new discussion in Announcements](https://github.com/Tadelebedo/tadelebedo.github.io/discussions/new?category=announcements). The title is the headline, the text is the post. Drag pictures into the text.
- **Edit or delete:** edit or delete the discussion. The page follows, and its address stays the same.
- **Hold a post back:** start the title with `Draft:`. It stays off the website, but people can still see it on GitHub.
- **Comments and reactions** come through [giscus](https://giscus.app) and are stored in the same discussion. Hide, delete or lock them there.

Only discussions written by the owner of this repository become posts. Do not edit the files in `blog/` by hand, because the next post replaces them.

## What you change yourself

Open `numbers.json` on GitHub, choose the pencil, change the number and commit. It holds the Earth Engine researchers and the theses you have supervised.

## Credits

- Satellite images: contains modified Copernicus Sentinel data 2026 (Sentinel-2B, 1 October 2026).
- Land cover: © ESA WorldCover project 2021, contains modified Copernicus Sentinel data (2021) processed by the ESA WorldCover consortium. Licence: CC BY 4.0.
- Country borders: Natural Earth (public domain). Map library: Leaflet. Typeface: Archivo.
