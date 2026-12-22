from datetime import datetime, timezone
from hashlib import sha256
import html
import os

from rss_to_wp.wordpress.client import WordPressClient
from rss_to_wp.content_quality import article_problem


def require(value, reason):
    if not value:
        raise SystemExit(reason)


site = os.environ["WORDPRESS_BASE_URL"].rstrip("/")
require(site == "https://tippahsports.com", "Different site")
require(datetime.now(timezone.utc) < datetime(2026, 12, 23, 6, tzinfo=timezone.utc), "Update expired")
username = os.environ["WORDPRESS_USERNAME"]
password = os.environ["WORDPRESS_APP_PASSWORD"]
client = WordPressClient(site, username, password)
expected = {'id': 8852, 'slug': 'belmont-ends-pine-grove-boys-run-in-games-under-50', 'link': 'https://tippahsports.com/tippah-county-sports/belmont-ends-pine-grove-boys-run-in-games-under-50/', 'categories': [43, 387], 'status': 'publish', 'date_gmt': '2026-12-22T19:20:37', 'modified_gmt': '2026-12-22T19:20:37', 'author': 3, 'featured_media': 8851, 'tags': [221, 349, 784, 897]}
fingerprints = {'title': 'e3d9c9c096e7b1fe70c2c492195a7546ac92577fce968fb762df381344f744fc', 'content': '6fb728b595c65ed6b15003ab9168439f24a34918b4d54a0665d1ca48c92e002a', 'excerpt': '38fe27683cfdad754c54f6f686fe78f4467e732bdf6947abd67d85e8523a7c2c'}
copy = {'title': 'Pine Grove boys fall to 8–1 when holding opponents below 50 points', 'excerpt': 'Pine Grove was 8–0 when it held opponents below 50 points before Belmont’s 49–44 win Tuesday. The teams meet again Dec. 30 in Ripley.', 'note': 'Correction, Dec. 22, 2026. An earlier version misstated which team’s score defined the streak. Pine Grove had won eight straight games in which its opponent scored fewer than 50 points.', 'after': 'Belmont beat Pine Grove 49–44 on Tuesday, Dec. 22, handing the Panthers their first loss this season in a game in which they held their opponent below 50 points.', 'before': 'Belmont beat Pine Grove 49-44 on Tuesday, Dec. 22, becoming the first team to defeat the Panthers in a game in which Pine Grove scored fewer than 50 points this season.'}


def corrected():
    r = client.session.get(client._api_url("posts/8852"), params={"context":"edit"},
                           timeout=20, allow_redirects=False)
    require(r.status_code == 200, "Cannot read original post")
    p = r.json()
    for field, value in expected.items():
        current = sorted(p[field]) if field == "tags" else p[field]
        require(value == current, "Original metadata changed on " + field)
    for field, value in fingerprints.items():
        require(sha256(html.unescape(p[field]["rendered"].strip()).encode()).hexdigest() == value,
                "Original text changed on " + field)
    raw = p["content"]["raw"]
    require(raw.count(copy["before"]) == 1 and "pine-grove-defense-christmas-break-dec22-2026.md" in raw,
            "Original wording or source changed")
    updated = raw.replace(copy["before"],copy["after"],1)
    require(updated.count("<p><em>Source:")==1,"Source format changed")
    updated = updated.replace("<p><em>Source:", "<p><em>"+copy["note"]+"</em></p>\n<p><em>Source:",1)
    require(not article_problem(dict(headline=copy["title"],body=updated,excerpt=copy["excerpt"])),
            "Editorial hold")
    return dict(title=copy["title"],excerpt=copy["excerpt"],content=updated)


data = corrected()
print("Verified article 8852, text fingerprints, metadata and reviewed revision")
if os.environ["APPLY_UPDATE"] == "true":
    require(corrected() == data,"Stop on concurrent changes")
    response = client.session.post(client._api_url("posts/8852"),json=data,timeout=25,allow_redirects=False)
    require(response.status_code==200,"Reconcile result before retry")
    current = response.json()
    require(current["link"] == expected["link"] and current["status"] == "publish"
            and current["featured_media"]==8851 and copy["note"] in current["content"]["raw"],
            "Inspect public article")
    print("Corrected published post 8852")
