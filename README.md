# Ustaadth Ishaaqs Projects

One page with links to all of Ustaadth Ishaaq's websites. Each time someone opens it, it looks for new and updated projects (`live.js`). GitHub also rebuilds it a few times a day (`update.py`):

- a new public repository appears once its website (GitHub Pages) is switched on, with the site's own title, description and icon
- the "Updated" dates follow each repository
- if a site changes its own title or description, the page follows
- a repository that is deleted or made private is removed

To choose the words, picture or order yourself, edit `projects.json`. To leave a repository out, add its name to `hide`. The page is made by `update.py`, so do not edit `index.html`.

**Visitor numbers** come from GoatCounter (zax1972.goatcounter.com). Each project is read from `/<repository>/unique-visitors` unless `projects.json` gives another `count`. SchoolTilaawah and Hans Wehr count visits (`"counts":"visit"`), the others count each device once. A new project shows a number once its site has a counter.

The Practice Orchard tree and the scene behind the Iraab Calculator calligraphy were painted with Stability AI's [SDXL-Turbo](https://huggingface.co/stabilityai/sdxl-turbo) picture model, which has its own licence: check it before any commercial use.
