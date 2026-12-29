import pytest
from playwright.sync_api import expect


class TestHomePageE2E:
    def test_home_page_is_accessed(self, page, start_app_server):
        failed_assets = []

        def check_asset(response):
            if (
                response.url.startswith(f"{start_app_server}/static/")
                and response.status >= 400
            ):
                failed_assets.append((response.url, response.status))

        page.on("response", check_asset)
        page.goto(start_app_server)
        page.evaluate("document.fonts.ready.then(() => true)")

        expect(page).to_have_title("Home")
        assert not failed_assets

    def test_home_locate_important_elements(self, page, start_app_server):
        go_to_page = start_app_server
        page.goto(go_to_page)

        expect(page.get_by_test_id("navigation_bar")).to_be_visible()
        search = page.get_by_role("textbox", name="Search the magazine archive")
        expect(search).to_be_visible()
        expect(search).to_be_empty()
        expect(search).to_have_attribute("placeholder", "Enter a word or phrase")
        guidance = "Use 4–200 characters. Diacritics are optional."
        expect(search).to_have_accessible_description(guidance)
        search.fill("abc")
        expect(page.get_by_text(guidance)).to_be_visible()
        assert not search.evaluate("field => field.validity.valid")
        expect(page.get_by_test_id("search_button")).to_be_visible()

        expect(
            page.get_by_role("heading", name="Magazines in the archive")
        ).to_be_visible()
        links = page.get_by_test_id("available_magazines").get_by_role("link")
        expect(links).to_have_text(["Albina (1866-1876)", "Amicul Şcoalei (1925-1935)"])
        for link in links.all():
            expect(link).to_have_attribute("target", "_blank")

    def test_home_directory_reflows_on_mobile(self, page, start_app_server):
        page.set_viewport_size({"width": 1280, "height": 800})
        page.goto(start_app_server)
        page.evaluate("document.fonts.ready.then(() => true)")
        illustration = page.locator("main img")
        expect(illustration).to_be_visible()
        assert illustration.evaluate("image => image.naturalWidth > 0")

        links = page.get_by_test_id("available_magazines").get_by_role("link")
        first, second = links.all()
        left, right = first.bounding_box(), second.bounding_box()
        assert left["x"] < right["x"] and left["y"] == right["y"]

        page.set_viewport_size({"width": 320, "height": 640})
        expect(illustration).to_be_hidden()
        top, bottom = first.bounding_box(), second.bounding_box()
        assert top["x"] == bottom["x"] and top["y"] < bottom["y"]
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")

    def test_home_clicking_on_magazine_name_opens_magazine_details(
        self, page, start_app_server
    ):
        start_page = start_app_server

        page.goto(start_page)
        with page.expect_popup() as new_page:
            page.get_by_role("link", name="Albina (1866-1876)").click()
        magazine_details_page = new_page.value

        expect(magazine_details_page).to_have_title("Albina (1866-1876) — Heritage Lib")
        magazine_details_page.set_viewport_size({"width": 320, "height": 640})
        table = magazine_details_page.get_by_role(
            "table", name="Issues and pages by year for Albina (1866-1876)"
        )
        expect(table.get_by_role("columnheader")).to_have_text(
            ["Year", "Issues", "Pages"]
        )
        expect(table.locator("tbody tr").first.locator("th, td")).to_have_text(
            ["ANUL 1866", "104", "364"]
        )
        assert magazine_details_page.evaluate(
            "document.documentElement.scrollWidth <= innerWidth"
        )

    @pytest.mark.parametrize("submit", ["keyboard", "button"])
    def test_home_searching_with_valid_term_opens_search_page(
        self, page, start_app_server, submit
    ):
        start_page = start_app_server

        page.goto(start_page)
        search = page.get_by_role("textbox", name="Search the magazine archive")
        search.fill("bucuresti")
        if submit == "keyboard":
            search.press("Enter")
        else:
            page.get_by_role("button", name="Search").click()

        expect(page).to_have_title("Search Results")
        expect(page).to_have_url(f"{start_page}/results/search?search_box=bucuresti")


@pytest.mark.parametrize(
    "path, status, heading",
    [
        ("/results/search?search_box=abc", 200, "Check your search term"),
        (
            "/results/search?search_box=zzzxxyyx",
            200,
            "No matches found for “zzzxxyyx”.",
        ),
        ("/missing", 404, "Page not found"),
    ],
)
def test_message_returns_to_search(page, start_app_server, path, status, heading):
    response = page.goto(f"{start_app_server}{path}")
    assert response.status == status
    expect(page.get_by_role("heading", name=heading)).to_be_visible()
    page.get_by_role("link", name="Back to search").click()
    expect(page).to_have_title("Home")


def open_search_results(page, start_app_server):
    page.goto(start_app_server)
    search = page.get_by_role("textbox", name="Search the magazine archive")
    search.fill("bucuresti")
    search.press("Enter")


class TestSearchPageE2E:
    def test_search_page_locate_important_elements(self, page, start_app_server):
        open_search_results(page, start_app_server)

        expect(page.get_by_test_id("navigation_bar")).to_be_visible()
        expect(page.get_by_test_id("go_back_home")).to_be_visible()
        expect(page.get_by_test_id("count_results")).to_have_text(
            "212 results for “bucuresti”"
        )
        expect(
            page.get_by_test_id("display_count_results_per_magazine")
        ).to_be_visible()
        expect(page.get_by_test_id("displayed_results")).to_be_visible()
        expect(page.get_by_test_id("pagination")).to_be_visible()
        header = page.get_by_test_id("navigation_bar")
        expect(header.locator('[aria-current="page"]')).to_have_count(0)
        expect(page.get_by_test_id("collapsed_count_results")).to_be_hidden()

    def test_go_back_to_home_page_button_opens_home_page(self, page, start_app_server):
        open_search_results(page, start_app_server)

        expect(page).to_have_title("Search Results")

        page.get_by_test_id("go_back_home").click()

        expect(page).to_have_title("Home")

    def test_display_count_results_per_magazine_button(self, page, start_app_server):
        open_search_results(page, start_app_server)

        toggle = page.get_by_role("button", name="Filter by magazine")
        filters = page.get_by_test_id("collapsed_count_results")
        toggle.click()
        expect(toggle).to_have_attribute("aria-expanded", "true")
        # Bootstrap ignores another toggle until the opening transition ends.
        expect(filters).to_have_class("collapse show")
        expect(filters).to_be_visible()
        expect(filters.get_by_role("button")).to_have_count(2)

        toggle.click()
        expect(toggle).to_have_attribute("aria-expanded", "false")
        expect(filters).to_be_hidden()

    def test_filter_and_paginate_on_mobile(self, page, start_app_server):
        page.set_viewport_size({"width": 320, "height": 640})
        open_search_results(page, start_app_server)
        page.get_by_test_id("display_count_results_per_magazine").click()
        page.get_by_role("button", name="Albina (1866-1876): 26").click()

        expect(page.get_by_test_id("go_back_to_all_results")).to_be_visible()
        heading = page.get_by_test_id("count_results_with_magazine_filter")
        expected = "26 results for “bucuresti” in Albina (1866-1876)"
        expect(heading).to_have_text(expected)
        pager = page.get_by_test_id("pagination")
        for label, number, length in [
            ("Next", 2, 10),
            ("Last", 3, 6),
            ("Previous", 2, 10),
            ("First", 1, 10),
        ]:
            pager.get_by_role("link", name=label).click()
            expect(pager.locator('[aria-current="page"]')).to_have_text(str(number))
            expect(heading).to_have_text(expected)
            expect(page.get_by_test_id("result")).to_have_count(length)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")

    def test_go_back_to_all_results_button(self, page, start_app_server):
        open_search_results(page, start_app_server)
        page.get_by_test_id("display_count_results_per_magazine").click()
        page.get_by_role("button", name="Albina (1866-1876): 26").click()
        page.get_by_test_id("go_back_to_all_results").click()

        # the go_back_to_all_results and count_results_with_magazine_filter
        # elements should not be visible anymore
        expect(page.get_by_test_id("go_back_to_all_results")).not_to_be_visible()
        expect(
            page.get_by_test_id("count_results_with_magazine_filter")
        ).not_to_be_visible()

    def test_displayed_results_have_correct_elements(self, page, start_app_server):
        open_search_results(page, start_app_server)

        # with the default settings there should be 10 results on the page
        expect(page.get_by_test_id("result")).to_have_count(10)
        expect(page.get_by_test_id("name")).to_have_count(10)
        expect(page.get_by_test_id("year")).to_have_count(10)
        expect(page.get_by_test_id("magazine_number")).to_have_count(10)
        expect(page.get_by_test_id("magazine_page")).to_have_count(10)
        expect(page.get_by_test_id("magazine_number_link")).to_have_count(10)
        expect(page.get_by_test_id("preview_content")).to_have_count(10)

    def test_magazine_link_will_open_a_different_tab(self, page, start_app_server):
        open_search_results(page, start_app_server)

        result = page.get_by_test_id("result").first
        expect(result.get_by_test_id("name")).to_have_text("Albina (1866-1876)")
        expect(result.get_by_test_id("year")).to_have_text("ANUL 1866")
        expect(result.get_by_test_id("magazine_number")).to_have_text("Nr.1")
        expect(result.get_by_test_id("magazine_page")).to_have_text("Page 2")
        preview = result.get_by_test_id("preview_content")
        expect(preview).to_contain_text("[...] inimicii.—")
        expect(preview.locator("mark").first).to_be_visible()
        link = result.get_by_role("link", name="Open PDF")
        expect(link).to_have_attribute("target", "_blank")

    class TestNavigationBarE2E:
        def test_navigation_bar_has_correct_links(self, page, start_app_server):
            start_page = start_app_server

            page.goto(start_page)

            header = page.get_by_test_id("navigation_bar")
            expect(header.get_by_text("Heritage Lib")).to_be_visible()
            expect(page.get_by_role("link", name="Home")).to_be_visible()
            expect(page.get_by_role("link", name="About")).to_be_visible()

        def test_navigation_fits_and_supports_keyboard_on_mobile(
            self, page, start_app_server
        ):
            page.set_viewport_size({"width": 320, "height": 640})
            page.goto(start_app_server)
            page.evaluate("document.fonts.ready.then(() => true)")

            header = page.get_by_test_id("navigation_bar")
            expect(header.get_by_text("Heritage Lib")).to_be_in_viewport(ratio=1)
            home = header.get_by_role("link", name="Home")
            about = header.get_by_role("link", name="About")
            for link in (home, about):
                expect(link).to_be_in_viewport(ratio=1)
                page.keyboard.press("Tab")
                expect(link).to_be_focused()
                expect(link).not_to_have_css("outline-style", "none")

            page.keyboard.press("Enter")
            expect(about).to_have_attribute("aria-current", "page")
            expect(home).not_to_have_attribute("aria-current", "page")

        def test_navigation_bar_links_work(self, page, start_app_server):
            start_page = start_app_server

            page.goto(start_page)

            page.get_by_role("link", name="About").click()
            expect(page).to_have_title("About")
            expect(
                page.get_by_role("heading", name="About the archive")
            ).to_be_visible()
            library = page.get_by_role("link", name="Central University Library")
            expect(library).to_have_attribute(
                "href", "https://documente.bcucluj.ro/periodice.html"
            )
            expect(library).to_have_attribute("target", "_blank")

            page.get_by_role("link", name="Home").click()
            expect(page).to_have_title("Home")
            expect(page.get_by_role("link", name="Home")).to_have_attribute(
                "aria-current", "page"
            )
