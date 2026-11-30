"""Guard the visible copy, video notice and optional contact in generated pages."""
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree
import json
import shutil

from bs4 import BeautifulSoup
from PIL import Image

from build_detail_preview import replace_sample_placeholders
import site_factory


def assert_rejected(project, data, message):
    project.write_text(json.dumps(data, ensure_ascii=False))
    try:
        site_factory.expected(project)
    except ValueError as error:
        assert message in str(error), error
        return
    raise AssertionError(f"Expected rejection: {message}")


with TemporaryDirectory() as temp:
    root = Path(temp)
    example = site_factory.ROOT / "examples/compact-property"
    shutil.copytree(example / "media", root / "media")
    source = site_factory.read(example / "project.json")
    fixture_source = next(iter(source["sources"]))
    Image.new("RGB", (192, 192), "#16274B").save(root / "media/test-favicon.png")
    source["assets"]["test_favicon"] = {"path": "media/test-favicon.png", "source": fixture_source}
    project = root / "project.json"
    for product in ("basic", "premium"):
        for layout in ("mobile-fixed", "desktop-expanded"):
            for target in ("local-preview", "leadyo-upload"):
                data = dict(
                    source, product=product, layout=layout,
                    delivery={"target": target, "favicon": "test_favicon"},
                    features={"splash": False, "side_motion": False},
                    site_chrome={"show_kakao_preview": False},
                    home_video={
                        "source": fixture_source,
                        "url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                        "notice": "연출 영상으로 실제와 다를 수 있습니다.",
                    },
                )
                project.write_text(json.dumps(data, ensure_ascii=False))
                _, files = site_factory.expected(project)
                home = BeautifulSoup(files["index.html"], "html.parser")
                assert home.select_one("#s-types .pattern-heading").get_text(" ", strip=True).count("도움말:") == 1
                assert home.select_one("#s-video > .video-note").get_text() == "※ 연출 영상으로 실제와 다를 수 있습니다."
                assert all("kakao-contact__button" not in files[page].decode() for page in site_factory.PAGES[product])
                assert "kakao-preview" not in files["reserve.html"].decode()
                if layout == "mobile-fixed":
                    panel = home.select_one(".kakao-contact--booking-only")
                    assert panel and len(panel.select("a.kakao-contact__reserve")) == 2
                pages_to_check = ("index.html", "complex.html") if product == "premium" else ("index.html",)
                for name in pages_to_check:
                    page = BeautifulSoup(files[name], "html.parser")
                    assert page.select_one("#s-building .pattern-heading p").get_text(" ", strip=True) == (
                        "블록과 동을 선택해 층별 라인과 주택형을 확인하세요."
                    )
                    assert page.select_one("#s-siteplan > .pattern-note").get_text().startswith("도움말:")
                    notice = page.select_one('[data-note-owner="s-siteplan"]').get_text()
                    assert "변경될 수 있습니다." in notice and "도움말:" not in notice
    data["site_chrome"]["show_kakao_preview"] = "false"
    assert_rejected(project, data, "show_kakao_preview must be boolean")
    data["site_chrome"]["show_kakao_preview"] = False
    data["home_video"]["notice"] = "※ 중복 표기"
    assert_rejected(project, data, "동영상 고지는")
    data["home_video"].pop("notice")
    data.update(
        product="basic", layout="mobile-fixed", site_chrome={},
        delivery={"target": "local-preview"},
    )
    project.write_text(json.dumps(data, ensure_ascii=False))
    _, files = site_factory.expected(project)
    assert b"kakao-contact__button" in files["index.html"]
    assert b"video-note" not in files["index.html"]

print("PASS: guidance, video disclosures and optional contact across layouts, products and targets")

editor_assets = site_factory.ROOT / 'assets/editor'
day_sample = site_factory.ROOT / 'examples/second-property/media/image-01.svg'
night_sample = editor_assets / 'hero-night-mobile-sample.svg'
fixtures = {
    'media/day.svg': day_sample.read_bytes(),
    'media/night.svg': night_sample.read_bytes(),
    # A customer-supplied image may contain similar copy. Both fixture markers are required.
    'media/other.svg': day_sample.read_bytes().replace(b'NOT A REAL PROPERTY', b'OFFICIAL CAMPAIGN'),
}
rendered = dict(fixtures)
replace_sample_placeholders(rendered)
for filename, theme in (('media/day.svg', 'light'), ('media/night.svg', 'dark')):
    image = ElementTree.fromstring(rendered[filename])
    assert image.get('data-theme') == theme and image.find('.//{*}text').text == 'Sample Image'
    assert site_factory.dimensions(rendered[filename], filename) == site_factory.dimensions(fixtures[filename], filename)
assert rendered['media/other.svg'] == fixtures['media/other.svg']
print('PASS 공통 예시 이미지 치환, 원본 크기, 주야간과 일반 이미지 보호')
