"""One-time Dec. 21 schedule update for the unchanged Ripley boys preview."""
from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO
import html
import os

import requests
from PIL import Image
from rss_to_wp.wordpress.client import WordPressClient
from rss_to_wp.wordpress.media import wp_upload_media
from rss_to_wp.content_quality import article_problem


def require(value, reason):
    if not value:
        raise SystemExit(reason)


site = os.environ["WORDPRESS_BASE_URL"].rstrip("/")
require(site == "https://tippahsports.com", "Different site")
require(datetime.now(timezone.utc) < datetime(2026, 12, 22, 6, tzinfo=timezone.utc), "Update expired")
username = os.environ["WORDPRESS_USERNAME"]
password = os.environ["WORDPRESS_APP_PASSWORD"]
client = WordPressClient(site, username, password)
expected = {'id': 8842, 'link': 'https://tippahsports.com/tippah-county-sports/ripley-boys-face-schedule-discrepancy-for-dec-30/', 'date_gmt': '2026-12-21T19:17:11', 'modified_gmt': '2026-12-21T19:17:11', 'status': 'publish', 'author': 3, 'featured_media': 8841, 'categories': [40, 387], 'slug': 'ripley-boys-face-schedule-discrepancy-for-dec-30', 'tags': [119, 850, 897, 977, 978]}
fingerprints = {'title': 'b6d7119a277f0a55c1eba2e63ecd2f7d1e561f18beb6ee5da2a6bc18ce4c8a75', 'content': '1f092246ac72218649606eac41a079681cf9d1726e3e84ccf4f06427b55f5833', 'excerpt': '995c6833b7c39410a73a707e058830af1475dd7e86530e652c7d043a62a2ac59'}
alt = 'Ripley at Corinth on Dec. 22. MaxPreps lists 3:30 p.m. Central for the boys. The North Mississippi Sports Network lists 4:30 p.m.'
note = '<p><strong>Update, Dec. 21, 2026.</strong> The <a href="https://www.maxpreps.com/ms/basketball/game/corinth-vs-ripley/12-22-2026/?c=1c7268ab-dd78-4637-99b3-21fc33276514">Dec. 22 game listing</a> and both teams’ MaxPreps schedules now show a 3:30 p.m. start for the varsity boys at Corinth. An earlier version and graphic listed 4:30 p.m. The <a href="https://www.watchnmsn.com/basketball/ripley">North Mississippi Sports Network</a> still lists 4:30 p.m. Check with the school before traveling.</p>'
before = 'Ripley takes two straight road wins into a 4:30 p.m. boys basketball game Tuesday at Corinth High School.'
after = 'Ripley takes two straight road wins into Tuesday’s boys basketball game at Corinth High School.'
filename = "ripley-corinth-dec22-listings-8842.png"
url = ("https://raw.githubusercontent.com/wallyrebel/MississippiNewsGroup/"
       "96188102e56f3da955735fb194ff5e894da09aac/data/public-records/" + 'ripley-biggersville-cordova-dec21-26.png')


def get(path, **params):
    r = client.session.get(client._api_url(path), params=params, timeout=20, allow_redirects=False)
    require(r.status_code == 200, f"Read of {path} failed with {r.status_code}")
    return r.json()


def check():
    p = get("posts/8842", context="edit")
    for field, value in expected.items():
        current = sorted(p[field]) if field == "tags" else p[field]
        require(value == current, "Stop, original metadata changed on " + field)
    for field, value in fingerprints.items():
        require(sha256(html.unescape(p[field]["rendered"].strip()).encode()).hexdigest() == value,
                "Stop, original text changed on " + field)
    text = p["content"]["raw"]
    require(text.count(before) == 1 and "537961e0-723e-41ae-9341-2171d7103b02" in text,
            "Unexpected article")
    updated = note + "\n" + text.replace(before, after, 1)
    require(not article_problem(dict(headline=p["title"]["raw"], body=updated,
                                    excerpt=p["excerpt"]["raw"])), "Editorial hold")
    return updated


check()
r = requests.get(url, timeout=25, allow_redirects=False)
require(r.status_code == 200 and sha256(r.content).hexdigest() == 'aa51224d16b88850c03faf6c4c6c8dc9eef7f2fe85a390ca4c22e1ab41af380c',
        "Reviewed graphic unavailable")
require(Image.open(BytesIO(r.content)).size == (1440, 810), "Graphic size changed")
require(not get("media", slug=filename[:-4]), "Reconcile existing image before doing anything else")
print("Verified original post 8842, article checks and graphic")
if os.environ["APPLY_UPDATE"] == "true":
    media_id = wp_upload_media(r.content, filename, alt, site, username, password, session=client.session)
    require(media_id, "Check media library before retry")
    print(f"Uploaded graphic ID {media_id}")
    media = get(f"media/{media_id}")
    require(media["alt_text"] == alt and media["source_url"].startswith(site + "/wp-content/uploads/")
            and media["slug"] == filename[:-4], "Check media before publication")
    image = requests.get(media["source_url"], timeout=20, allow_redirects=False)
    require(image.status_code == 200 and sha256(image.content).digest() == sha256(r.content).digest(),
            "Check image before publication")
    updated = check()
    response = client.session.post(client._api_url("posts/8842"),
                                   json={"content": updated, "featured_media": media_id},
                                   timeout=25, allow_redirects=False)
    require(response.status_code == 200, "Verify public result before any retry")
    current = response.json()
    require(current["link"] == expected["link"] and current["id"] == 8842 and
            current["featured_media"] == media_id and current["status"] == "publish", "Inspect public post")
    print("Updated post 8842. Verify the live graphic and article.")

