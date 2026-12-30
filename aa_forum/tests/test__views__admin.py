"""
Tests for the admin views
"""

# Standard Library
import json
from http import HTTPStatus

# Third Party
from django_webtest import WebTest
from faker import Faker

# Django
from django.urls import reverse

# Alliance Auth
from allianceauth.tests.auth_utils import AuthUtils
from allianceauth.utils.testing import NoSocketsTestCase

# AA Forum
from aa_forum.models import Board, Category, Setting
from aa_forum.tests.fixtures.randomise import random_id

fake = Faker()

VIEWS_PATH = "aa_forum.views.admin"


class TestAdminViews(NoSocketsTestCase):
    """
    Test the admin views
    """

    def setUp(self) -> None:
        """
        Set up user

        :return:
        :rtype:
        """

        super().setUp()
        self.user = AuthUtils.create_member(username="Jean-Luc_Picard")
        AuthUtils.add_main_character_2(
            user=self.user,
            name="Jean-Luc Picard",
            character_id=random_id(),
            corp_id=2001,
            corp_name="Starfleet Command",
            corp_ticker="SFC",
            alliance_id=3001,
            alliance_name="United Federation of Planets",
            disconnect_signals=True,
        )
        self.user = AuthUtils.add_permissions_to_user(
            perms=[
                AuthUtils.get_permission_by_name(perm="aa_forum.basic_access"),
                AuthUtils.get_permission_by_name(perm="aa_forum.manage_forum"),
            ],
            user=self.user,
        )

    def test_category_create_saves_category_and_boards(self) -> None:
        """
        Test that creating a category saves the category and its boards

        :return:
        """

        self.client.force_login(user=self.user)

        response = self.client.post(
            path=reverse(viewname="aa_forum:admin_category_create"),
            data={
                "new-category-name": "Science",
                "new-category-boards": "Physics\nChemistry",
            },
        )

        self.assertRedirects(
            response=response,
            expected_url=reverse(viewname="aa_forum:admin_categories_and_boards"),
        )
        self.assertTrue(Category.objects.filter(name="Science").exists())
        self.assertTrue(Board.objects.filter(name="Physics").exists())
        self.assertTrue(Board.objects.filter(name="Chemistry").exists())

    def test_category_edit_saves_category(self) -> None:
        """
        Test that editing a category saves the changes

        :return:
        """

        category = Category.objects.create(name="Science")
        self.client.force_login(user=self.user)

        response = self.client.post(
            path=reverse(
                viewname="aa_forum:admin_category_edit",
                args=[category.pk],
            ),
            data={f"edit-category-{category.pk}-name": "Engineering"},
        )

        category.refresh_from_db()
        self.assertEqual(first=category.name, second="Engineering")
        self.assertRedirects(
            response=response,
            expected_url=reverse(viewname="aa_forum:admin_categories_and_boards"),
        )

    def test_board_create_rejects_invalid_form(self) -> None:
        """
        Test that creating a board with an invalid form is rejected

        :return:
        """

        category = Category.objects.create(name="Science")
        self.client.force_login(user=self.user)

        response = self.client.post(
            path=reverse(
                viewname="aa_forum:admin_board_create",
                args=[category.pk],
            ),
            data={
                f"new-board-in-category-{category.pk}-name": "",
            },
        )

        self.assertRedirects(
            response=response,
            expected_url=reverse(viewname="aa_forum:admin_categories_and_boards"),
        )

    def test_board_create_saves_board(self) -> None:
        """
        Test that creating a board saves the board

        :return:
        """

        category = Category.objects.create(name="Science")
        self.client.force_login(user=self.user)

        response = self.client.post(
            path=reverse(
                viewname="aa_forum:admin_board_create",
                args=[category.pk],
            ),
            data={
                f"new-board-in-category-{category.pk}-name": "Physics",
                f"new-board-in-category-{category.pk}-description": "",
                f"new-board-in-category-{category.pk}-discord_webhook": "",
            },
        )

        self.assertTrue(
            Board.objects.filter(name="Physics", category=category).exists()
        )
        self.assertRedirects(
            response=response,
            expected_url=reverse(viewname="aa_forum:admin_categories_and_boards"),
        )

    def test_category_create_rejects_invalid_form(self) -> None:
        """
        Test that creating a category with an invalid form is rejected

        :return:
        """

        self.client.force_login(user=self.user)

        response = self.client.post(
            path=reverse(viewname="aa_forum:admin_category_create"),
            data={"name": ""},
        )

        self.assertRedirects(
            response=response,
            expected_url=reverse(viewname="aa_forum:admin_categories_and_boards"),
        )

    def test_category_edit_get_redirects(self) -> None:
        """
        Test that accessing the category edit page via GET redirects

        :return:
        """

        category = Category.objects.create(name="Science")
        self.client.force_login(user=self.user)

        response = self.client.get(
            path=reverse(
                viewname="aa_forum:admin_category_edit",
                args=[category.pk],
            ),
        )

        self.assertRedirects(
            response=response,
            expected_url=reverse(viewname="aa_forum:admin_categories_and_boards"),
        )

    def test_category_edit_rejects_invalid_form(self) -> None:
        """
        Test that editing a category with an invalid form is rejected

        :return:
        """

        category = Category.objects.create(name="Science")
        self.client.force_login(user=self.user)

        response = self.client.post(
            path=reverse(
                viewname="aa_forum:admin_category_edit",
                args=[category.pk],
            ),
            data={"name": ""},
        )

        self.assertRedirects(
            response=response,
            expected_url=reverse(viewname="aa_forum:admin_categories_and_boards"),
        )

    def test_board_create_child_get_redirects(self) -> None:
        """
        Test that accessing the board create child page via GET redirects

        :return:
        """

        category = Category.objects.create(name="Science")
        board = Board.objects.create(name="Physics", category=category)
        self.client.force_login(user=self.user)

        response = self.client.get(
            path=reverse(
                viewname="aa_forum:admin_board_create_child",
                args=[category.pk, board.pk],
            ),
        )

        self.assertRedirects(
            response=response,
            expected_url=reverse(viewname="aa_forum:admin_categories_and_boards"),
        )

    def test_board_create_child_rejects_invalid_form(self) -> None:
        """
        Test that creating a child board with an invalid form is rejected

        :return:
        """

        category = Category.objects.create(name="Science")
        parent_board = Board.objects.create(name="Physics", category=category)
        self.client.force_login(user=self.user)

        response = self.client.post(
            path=reverse(
                viewname="aa_forum:admin_board_create_child",
                args=[category.pk, parent_board.pk],
            ),
            data={"name": ""},
        )

        self.assertRedirects(
            response=response,
            expected_url=reverse(viewname="aa_forum:admin_categories_and_boards"),
        )

    def test_board_edit_saves_board(self) -> None:
        """
        Test that editing a board saves the changes

        :return:
        """

        category = Category.objects.create(name="Science")
        board = Board.objects.create(name="Physics", category=category)
        self.client.force_login(user=self.user)

        response = self.client.post(
            path=reverse(
                viewname="aa_forum:admin_board_edit",
                args=[category.pk, board.pk],
            ),
            data={
                f"edit-board-{board.pk}-name": "Astrophysics",
                f"edit-board-{board.pk}-description": "",
                f"edit-board-{board.pk}-discord_webhook": "",
            },
        )

        board.refresh_from_db()
        self.assertEqual(first=board.name, second="Astrophysics")
        self.assertRedirects(
            response=response,
            expected_url=reverse(viewname="aa_forum:admin_categories_and_boards"),
        )

    def test_board_edit_rejects_invalid_form(self) -> None:
        """
        Test that editing a board with an invalid form is rejected

        :return:
        """

        category = Category.objects.create(name="Science")
        board = Board.objects.create(name="Physics", category=category)
        self.client.force_login(user=self.user)

        response = self.client.post(
            path=reverse(
                viewname="aa_forum:admin_board_edit",
                args=[category.pk, board.pk],
            ),
            data={"name": ""},
        )

        self.assertRedirects(
            response=response,
            expected_url=reverse(viewname="aa_forum:admin_categories_and_boards"),
        )

    def test_category_create_get_redirects(self) -> None:
        """
        Test that accessing the category create page via GET redirects

        :return:
        """

        self.client.force_login(user=self.user)

        response = self.client.get(
            path=reverse(viewname="aa_forum:admin_category_create"),
        )

        self.assertRedirects(
            response=response,
            expected_url=reverse(viewname="aa_forum:admin_categories_and_boards"),
        )

    def test_board_create_get_redirects(self) -> None:
        """
        Test that accessing the board create page via GET redirects

        :return:
        """

        category = Category.objects.create(name="Science")
        self.client.force_login(user=self.user)

        response = self.client.get(
            path=reverse(
                viewname="aa_forum:admin_board_create",
                args=[category.pk],
            ),
        )

        self.assertRedirects(
            response=response,
            expected_url=reverse(viewname="aa_forum:admin_categories_and_boards"),
        )

    def test_board_edit_get_redirects(self) -> None:
        """
        Test that accessing the board edit page via GET redirects

        :return:
        """

        category = Category.objects.create(name="Science")
        board = Board.objects.create(name="Physics", category=category)
        self.client.force_login(user=self.user)

        response = self.client.get(
            path=reverse(
                viewname="aa_forum:admin_board_edit",
                args=[category.pk, board.pk],
            ),
        )

        self.assertRedirects(
            response=response,
            expected_url=reverse(viewname="aa_forum:admin_categories_and_boards"),
        )

    def test_ajax_category_order_get_returns_false(self) -> None:
        """
        Test that accessing the ajax category order endpoint via GET returns False

        :return:
        """

        self.client.force_login(user=self.user)

        response = self.client.get(
            path=reverse(viewname="aa_forum:admin_ajax_category_order"),
        )

        self.assertDictEqual(d1=response.json(), d2={"success": False})

    def test_ajax_board_order_get_returns_false(self) -> None:
        """
        Test that accessing the ajax board order endpoint via GET returns False

        :return:
        """

        self.client.force_login(user=self.user)

        response = self.client.get(
            path=reverse(viewname="aa_forum:admin_ajax_board_order"),
        )

        self.assertDictEqual(d1=response.json(), d2={"success": False})

    def test_board_order_rejects_missing_boards_key(self) -> None:
        """
        Test that the board order endpoint rejects requests missing the 'boards' key

        :return:
        """

        self.client.force_login(user=self.user)

        response = self.client.post(
            path=reverse(viewname="aa_forum:admin_ajax_board_order"),
            data=json.dumps({}),
            content_type="application/json",
        )

        self.assertEqual(first=response.status_code, second=HTTPStatus.NO_CONTENT)

    def test_should_delete_category(self):
        """
        Test should delete a category

        :return:
        :rtype:
        """

        # given
        category = Category.objects.create(name="Category")
        self.client.force_login(user=self.user)

        # when
        res = self.client.get(
            path=reverse(viewname="aa_forum:admin_category_delete", args=[category.pk])
        )

        # then
        self.assertRedirects(res, reverse("aa_forum:admin_categories_and_boards"))
        self.assertFalse(Category.objects.filter(pk=category.pk).exists())

    def test_should_raise_404_when_delete_category_not_found(self):
        """
        Test should raise 404 when category not found on delete

        :return:
        :rtype:
        """

        # given
        Category.objects.create(name="Category")
        self.client.force_login(user=self.user)

        # when
        res = self.client.get(
            path=reverse(viewname="aa_forum:admin_category_delete", args=[0])
        )

        # then
        self.assertEqual(first=res.status_code, second=HTTPStatus.NOT_FOUND)

    def test_should_delete_board(self):
        """
        Test should delete board

        :return:
        :rtype:
        """

        # given
        category = Category.objects.create(name="Category")
        board = Board.objects.create(name="Board", category=category)
        self.client.force_login(user=self.user)

        # when
        res = self.client.get(
            path=reverse(
                viewname="aa_forum:admin_board_delete", args=[category.pk, board.pk]
            )
        )

        # then
        self.assertRedirects(
            response=res,
            expected_url=reverse(viewname="aa_forum:admin_categories_and_boards"),
        )
        self.assertFalse(expr=Board.objects.filter(pk=board.pk).exists())

    def test_should_raise_404_when_delete_board_not_found(self):
        """
        Test should raise 404 when board not found on delete

        :return:
        :rtype:
        """

        # given
        category = Category.objects.create(name="Category")
        Board.objects.create(name="Board", category=category)
        self.client.force_login(user=self.user)

        # when
        res = self.client.get(
            path=reverse(viewname="aa_forum:admin_board_delete", args=[category.pk, 0])
        )

        # then
        self.assertEqual(first=res.status_code, second=HTTPStatus.NOT_FOUND)

    def test_should_save_categories_order(self):
        """
        Test should save category order

        :return:
        :rtype:
        """

        # given
        category_1 = Category.objects.create(name="Category 1")
        category_2 = Category.objects.create(name="Category 2")
        self.client.force_login(user=self.user)

        # when
        res = self.client.post(
            path=reverse(viewname="aa_forum:admin_ajax_category_order"),
            data=json.dumps(
                {
                    "categories": [
                        {"catId": category_1.pk, "catOrder": 1},
                        {"catId": category_2.pk, "catOrder": 2},
                    ]
                }
            ),
            content_type="application/json",
        )

        # then
        self.assertDictEqual(d1=res.json(), d2={"success": True})
        category_1.refresh_from_db()
        self.assertEqual(first=category_1.order, second=1)
        category_2.refresh_from_db()
        self.assertEqual(first=category_2.order, second=2)

    def test_should_save_categories_order_and_handle_errors(self):
        """
        Test should save the category order and handle errors

        :return:
        :rtype:
        """

        # given
        category_1 = Category.objects.create(name="Category 1")
        self.client.force_login(user=self.user)

        # when
        res = self.client.post(
            path=reverse(viewname="aa_forum:admin_ajax_category_order"),
            data=json.dumps(
                {
                    "categories": [
                        {"catId": category_1.pk, "catOrder": 1},
                        {"catId": 0, "catOrder": 2},
                    ]
                }
            ),
            content_type="application/json",
        )

        # then
        self.assertDictEqual(d1=res.json(), d2={"success": True})
        category_1.refresh_from_db()
        self.assertEqual(first=category_1.order, second=1)

    def test_should_save_boards_order(self):
        """
        Test should save board order

        :return:
        :rtype:
        """

        # given
        category = Category.objects.create(name="Category")
        board_1 = Board.objects.create(name="Board 1", category=category)
        board_2 = Board.objects.create(name="Board 2", category=category)
        self.client.force_login(user=self.user)

        # when
        res = self.client.post(
            path=reverse(viewname="aa_forum:admin_ajax_board_order"),
            data=json.dumps(
                {
                    "boards": [
                        {"boardId": board_1.pk, "boardOrder": 1},
                        {"boardId": board_2.pk, "boardOrder": 2},
                    ]
                }
            ),
            content_type="application/json",
        )

        # then
        self.assertDictEqual(d1=res.json(), d2={"success": True})
        board_1.refresh_from_db()
        self.assertEqual(first=board_1.order, second=1)
        board_2.refresh_from_db()
        self.assertEqual(first=board_2.order, second=2)

    def test_should_create_child_board(self):
        """
        Test should create child board

        :return:
        :rtype:
        """

        # given
        category = Category.objects.create(name="Category")
        board_1 = Board.objects.create(name="Board 1", category=category)
        self.client.force_login(user=self.user)

        # when
        res = self.client.post(
            path=reverse(
                viewname="aa_forum:admin_board_create_child",
                args=[category.pk, board_1.pk],
            ),
            data={
                f"new-child-board-{board_1.pk}-name": "Child Board 1",
                f"new-child-board-{board_1.pk}-description": "",
                f"new-child-board-{board_1.pk}-discord_webhook": "",
                f"new-child-board-{board_1.pk}-use_webhook_for_replies": False,
            },
        )
        child_board = Board.objects.get(name="Child Board 1")

        # then
        self.assertTrue(Board.objects.filter(pk=child_board.pk).exists())
        self.assertRedirects(
            response=res,
            expected_url=reverse(viewname="aa_forum:admin_categories_and_boards"),
        )

    def test_should_save_boards_order_and_handle_errors(self):
        """
        Test should save board order and handle errors

        :return:
        :rtype:
        """

        # given
        category = Category.objects.create(name="Category")
        board_1 = Board.objects.create(name="Board 1", category=category)
        self.client.force_login(user=self.user)

        # when
        res = self.client.post(
            path=reverse(viewname="aa_forum:admin_ajax_board_order"),
            data=json.dumps(
                {
                    "boards": [
                        {"boardId": board_1.pk, "boardOrder": 1},
                        {"boardId": 0, "boardOrder": 2},
                    ]
                }
            ),
            content_type="application/json",
        )

        # then
        self.assertDictEqual(d1=res.json(), d2={"success": True})
        board_1.refresh_from_db()
        self.assertEqual(first=board_1.order, second=1)


class TestAdminCategoriesAndBoardsUI(WebTest):
    """
    Tests for the Admin UI
    """

    def setUp(self) -> None:
        """
        Set up test data

        :return:
        :rtype:
        """

        super().setUp()
        self.user = AuthUtils.create_member(username="Jean-Luc_Picard")
        AuthUtils.add_main_character_2(
            user=self.user,
            name="Jean-Luc Picard",
            character_id=random_id(),
            corp_id=2001,
            corp_name="Starfleet Command",
            corp_ticker="SFC",
            alliance_id=3001,
            alliance_name="United Federation of Planets",
            disconnect_signals=True,
        )
        self.user = AuthUtils.add_permissions_to_user(
            perms=[
                AuthUtils.get_permission_by_name(perm="aa_forum.basic_access"),
                AuthUtils.get_permission_by_name(perm="aa_forum.manage_forum"),
            ],
            user=self.user,
        )

    def test_should_create_category(self):
        """
        Test should create category

        :return:
        :rtype:
        """

        # given
        self.app.set_user(user=self.user)
        page = self.app.get(
            url=reverse(viewname="aa_forum:admin_categories_and_boards")
        )

        # when
        form = page.forms["aa-forum-form-admin-new-category"]
        form["new-category-name"] = "Category"

        # Ensure CSRF cookie is present for webtest (Django requires a CSRF cookie
        # in addition to the hidden csrfmiddlewaretoken input). Extract the token
        # from the form and set it as the csrftoken cookie so the POST passes
        # Django's CSRF validation when running under webtest.
        try:
            csrf_token = form["csrfmiddlewaretoken"].value
            self.app.set_cookie("csrftoken", csrf_token)
        except Exception:
            # If the token is not present for some reason, let the submit fail
            # so the test surface shows the real error.
            pass

        response = form.submit().follow()

        # then
        self.assertTemplateUsed(
            response=response,
            template_name="aa_forum/view/administration/categories-and-boards.html",
        )
        new_category = Category.objects.last()
        self.assertEqual(first=new_category.name, second="Category")

    def test_should_edit_category(self):
        """
        Test should edit category

        :return:
        :rtype:
        """

        # given
        category = Category.objects.create(name="Category")
        self.app.set_user(user=self.user)
        page = self.app.get(
            url=reverse(viewname="aa_forum:admin_categories_and_boards")
        )

        # when
        form = page.forms[f"aa-forum-form-admin-edit-category-{category.pk}"]
        form[f"edit-category-{category.pk}-name"] = "Dummy"

        # Ensure CSRF cookie is present for webtest (Django requires a CSRF cookie
        # in addition to the hidden csrfmiddlewaretoken input). Extract the token
        # from the form and set it as the csrftoken cookie so the POST passes
        # Django's CSRF validation when running under webtest.
        try:
            csrf_token = form["csrfmiddlewaretoken"].value
            self.app.set_cookie("csrftoken", csrf_token)
        except Exception:
            # If the token is not present for some reason, let the submit fail
            # so the test surface shows the real error.
            pass

        response = form.submit().follow()

        # then
        self.assertTemplateUsed(
            response=response,
            template_name="aa_forum/view/administration/categories-and-boards.html",
        )
        category.refresh_from_db()
        self.assertEqual(first=category.name, second="Dummy")

    def test_should_add_board_to_category(self):
        """
        Test should add board to category

        :return:
        :rtype:
        """

        # given
        category = Category.objects.create(name="Category")
        self.app.set_user(user=self.user)
        page = self.app.get(
            url=reverse(viewname="aa_forum:admin_categories_and_boards")
        )

        # when
        form = page.forms[f"aa-forum-form-admin-add-board-{category.pk}"]
        form[f"new-board-in-category-{category.pk}-name"] = "Board"

        # Ensure CSRF cookie is present for webtest (Django requires a CSRF cookie
        # in addition to the hidden csrfmiddlewaretoken input). Extract the token
        # from the form and set it as the csrftoken cookie so the POST passes
        # Django's CSRF validation when running under webtest.
        try:
            csrf_token = form["csrfmiddlewaretoken"].value
            self.app.set_cookie("csrftoken", csrf_token)
        except Exception:
            # If the token is not present for some reason, let the submit fail
            # so the test surface shows the real error.
            pass

        response = form.submit().follow()

        # then
        self.assertTemplateUsed(
            response=response,
            template_name="aa_forum/view/administration/categories-and-boards.html",
        )
        new_board = category.boards.last()
        self.assertEqual(first=new_board.name, second="Board")

    def test_should_edit_board(self):
        """
        Test should edit board

        :return:
        :rtype:
        """

        # given
        category = Category.objects.create(name="Category")
        board = Board.objects.create(name="Board", category=category)
        self.app.set_user(user=self.user)
        page = self.app.get(
            url=reverse(viewname="aa_forum:admin_categories_and_boards")
        )

        # when
        form = page.forms[f"aa-forum-form-edit-board-{board.pk}"]
        form[f"edit-board-{board.pk}-name"] = "Dummy"

        # Ensure CSRF cookie is present for webtest (Django requires a CSRF cookie
        # in addition to the hidden csrfmiddlewaretoken input). Extract the token
        # from the form and set it as the csrftoken cookie so the POST passes
        # Django's CSRF validation when running under webtest.
        try:
            csrf_token = form["csrfmiddlewaretoken"].value
            self.app.set_cookie("csrftoken", csrf_token)
        except Exception:
            # If the token is not present for some reason, let the submit fail
            # so the test surface shows the real error.
            pass

        response = form.submit().follow()

        # then
        self.assertTemplateUsed(
            response=response,
            template_name="aa_forum/view/administration/categories-and-boards.html",
        )
        board.refresh_from_db()
        self.assertEqual(first=board.name, second="Dummy")


class TestAdminForumSettingsUI(WebTest):
    """
    Tests for the Settings UI
    """

    def setUp(self) -> None:
        """
        Set up test data

        :return:
        :rtype:
        """

        super().setUp()
        self.user_with_management_access = AuthUtils.create_member(
            username="Jean-Luc Picard"
        )
        AuthUtils.add_main_character_2(
            user=self.user_with_management_access,
            name="Jean-Luc Picard",
            character_id=random_id(),
            corp_id=2001,
            corp_name="Starfleet Command",
            corp_ticker="SFC",
            alliance_id=3001,
            alliance_name="United Federation of Planets",
            disconnect_signals=True,
        )
        self.user_with_management_access = AuthUtils.add_permissions_to_user(
            perms=[
                AuthUtils.get_permission_by_name(perm="aa_forum.basic_access"),
                AuthUtils.get_permission_by_name(perm="aa_forum.manage_forum"),
            ],
            user=self.user_with_management_access,
        )
        self.user_with_basic_access = AuthUtils.create_member(username="William_Riker")
        AuthUtils.add_main_character_2(
            user=self.user_with_basic_access,
            name="William Riker",
            character_id=random_id(),
            corp_id=2001,
            corp_name="Starfleet Command",
            corp_ticker="SFC",
            alliance_id=3001,
            alliance_name="United Federation of Planets",
            disconnect_signals=True,
        )
        self.user_with_basic_access = AuthUtils.add_permissions_to_user(
            perms=[
                AuthUtils.get_permission_by_name(perm="aa_forum.basic_access"),
            ],
            user=self.user_with_basic_access,
        )

    def test_should_show_forum_settings(self):
        """
        Test should show forum settings

        :return:
        :rtype:
        """

        # given
        self.app.set_user(user=self.user_with_management_access)

        # when
        page = self.app.get(url=reverse(viewname="aa_forum:admin_forum_settings"))

        # then
        self.assertTemplateUsed(
            response=page,
            template_name="aa_forum/view/administration/forum-settings.html",
        )

    def test_should_not_show_forum_settings(self):
        """
        Test should not show forum settings

        :return:
        :rtype:
        """

        # given
        self.app.set_user(user=self.user_with_basic_access)

        # when
        page = self.app.get(url=reverse(viewname="aa_forum:admin_forum_settings"))

        # then
        self.assertRedirects(
            response=page,
            expected_url="/account/login/?next=/forum/-/admin/forum-settings/",
        )

    def test_should_update_forum_settings(self):
        """
        Test should update forum settings

        :return:
        :rtype:
        """

        # given
        self.app.set_user(user=self.user_with_management_access)
        page = self.app.get(url=reverse(viewname="aa_forum:admin_forum_settings"))
        forum_settings = Setting.objects.get(pk=1)

        # when
        form = page.forms["aa-forum-form-settings-modify"]
        form["user_signature_length"] = 500

        # Ensure CSRF cookie is present for webtest (Django requires a CSRF cookie
        # in addition to the hidden csrfmiddlewaretoken input). Extract the token
        # from the form and set it as the csrftoken cookie so the POST passes
        # Django's CSRF validation when running under webtest.
        try:
            csrf_token = form["csrfmiddlewaretoken"].value
            self.app.set_cookie("csrftoken", csrf_token)
        except Exception:
            # If the token is not present for some reason, let the submit fail
            # so the test surface shows the real error.
            pass

        page = form.submit().follow()

        # then
        self.assertTemplateUsed(
            response=page,
            template_name="aa_forum/view/administration/forum-settings.html",
        )

        forum_settings_updated = Setting.objects.get(pk=1)

        self.assertEqual(first=forum_settings.user_signature_length, second=750)
        self.assertEqual(first=forum_settings_updated.user_signature_length, second=500)

    def test_should_not_update_forum_settings_on_empty_value(self):
        """
        Test should not update forum settings on empty value

        :return:
        :rtype:
        """

        # given
        self.app.set_user(user=self.user_with_management_access)
        page = self.app.get(url=reverse(viewname="aa_forum:admin_forum_settings"))
        forum_settings = Setting.objects.get(pk=1)

        # when
        form = page.forms["aa-forum-form-settings-modify"]
        form["user_signature_length"] = ""

        # Ensure CSRF cookie is present for webtest (Django requires a CSRF cookie
        # in addition to the hidden csrfmiddlewaretoken input). Extract the token
        # from the form and set it as the csrftoken cookie so the POST passes
        # Django's CSRF validation when running under webtest.
        try:
            csrf_token = form["csrfmiddlewaretoken"].value
            self.app.set_cookie("csrftoken", csrf_token)
        except Exception:
            # If the token is not present for some reason, let the submit fail
            # so the test surface shows the real error.
            pass

        page = form.submit()

        # then
        self.assertTemplateUsed(
            response=page,
            template_name="aa_forum/view/administration/forum-settings.html",
        )

        forum_settings_updated = Setting.objects.get(pk=1)

        self.assertEqual(
            first=forum_settings.user_signature_length,
            second=forum_settings_updated.user_signature_length,
        )

        messages = list(page.context["messages"])

        expected_message = (
            "<h4>Error!</h4><p>Something went wrong, please check your input.</p>"
        )
        self.assertEqual(first=len(messages), second=1)
        self.assertEqual(first=str(messages[0]), second=expected_message)

    def test_should_return_correct_model_string(self):
        """
        Test should return the correct model string

        :return:
        :rtype:
        """

        # given
        forum_settings = Setting.objects.get(pk=1)

        # then
        self.assertEqual(first=str(forum_settings), second="Forum settings")
