from src.collection.seiko_official import product_links, product_photos

HTML = '''
<a href="/us-en/products/5sports/srpl83">x</a><a href="/us-en/products/5sports/about">x</a>
<a href="/us-en/products/5sports/skx-series">x</a><a href="/us-en/products/5sports/srpg35">x</a>
<img src="/us-en/-/media/Images/GlobalEn/Seiko/Home/products/5sports/A/SRPL83K1_01_1x1.jpg?mh=1">
<img src="/us-en/-/media/Images/GlobalEn/Seiko/Home/products/5sports/A/SRPL83K1_02_1x1.jpg">
<img src="/us-en/-/media/Images/America/Seiko/Home/products/coutura/Coutura_SSB434_1000x1000.jpg">
<img src="/us-en/-/media/Images/GlobalEn/Seiko/Home/products/5sports/B/SRPG35K1_01_1x1.jpg">
<img src="/us-en/-/media/Images/GlobalEn/Seiko/Home/products/5sports/C/SRPL83K1.png">
<img src="/us-en/-/media/Images/GlobalEn/Seiko/Home/products/5sports/C/SRPL83K1_box.png">
<img src="/us-en/-/media/Images/GlobalEn/Seiko/Home/products/5sports/C/SRPL83K1_3.jpg">
'''


def test_product_links_keep_only_reference_pages():
    assert product_links(HTML, "5sports") == ["/us-en/products/5sports/srpg35", "/us-en/products/5sports/srpl83"]


def test_photos_belong_to_the_page_reference():
    photos = product_photos(HTML, "srpl83")
    assert [reference for reference, _ in photos] == ["SRPL83K1"] * 4
    assert not any("_box" in path for _, path in photos)
    assert all("SRPG35" not in path and "?" not in path for _, path in photos)
