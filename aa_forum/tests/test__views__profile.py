"""
Integration tests for the Forum app
"""

# Third Party
from django_webtest import WebTest
from faker import Faker

# Django
from django.urls import reverse

# Alliance Auth
from allianceauth.tests.auth_utils import AuthUtils

# AA Forum
from aa_forum.models import Setting, UserProfile
from aa_forum.tests.fixtures.randomise import random_id

fake = Faker()


class TestProfileUI(WebTest):
    """
    Tests for the Profile UI
    """

    def setUp(self) -> None:
        """
        Set up test data

        :return:
        :rtype:
        """

        super().setUp()

        self.user_with_basic_access = AuthUtils.create_member(
            username="Jean-Luc Picard"
        )
        AuthUtils.add_main_character_2(
            user=self.user_with_basic_access,
            name="Jean-Luc Picard",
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
        self.user2_with_basic_access = AuthUtils.create_member(username="William_Riker")
        AuthUtils.add_main_character_2(
            user=self.user2_with_basic_access,
            name="William Riker",
            character_id=random_id(),
            corp_id=2001,
            corp_name="Starfleet Command",
            corp_ticker="SFC",
            alliance_id=3001,
            alliance_name="United Federation of Planets",
            disconnect_signals=True,
        )
        self.user2_with_basic_access = AuthUtils.add_permissions_to_user(
            perms=[
                AuthUtils.get_permission_by_name(perm="aa_forum.basic_access"),
            ],
            user=self.user2_with_basic_access,
        )
        self.user_without_access = AuthUtils.create_member(username="Data")
        AuthUtils.add_main_character_2(
            user=self.user_without_access,
            name="Data",
            character_id=random_id(),
            corp_id=2001,
            corp_name="Starfleet Command",
            corp_ticker="SFC",
            alliance_id=3001,
            alliance_name="United Federation of Planets",
            disconnect_signals=True,
        )

    def test_should_show_profile_index(self):
        """
        Test should show profile index

        :return:
        :rtype:
        """

        # given
        self.app.set_user(user=self.user_with_basic_access)

        # when
        response = self.app.get(url=reverse(viewname="aa_forum:profile_index"))

        # then
        self.assertTemplateUsed(
            response=response, template_name="aa_forum/view/profile/index.html"
        )

    def test_should_not_show_profile_index(self):
        """
        Test should not show profile index

        :return:
        :rtype:
        """

        # given
        self.app.set_user(user=self.user_without_access)

        # when
        response = self.app.get(url=reverse(viewname="aa_forum:profile_index"))

        # then
        self.assertRedirects(
            response=response, expected_url="/account/login/?next=/forum/-/profile/"
        )

    def test_should_create_user_profile(self):
        """
        Test should create a user profile

        :return:
        :rtype:
        """

        # given (Should raise a DoesNotExist exception)
        with self.assertRaises(expected_exception=UserProfile.DoesNotExist):
            UserProfile.objects.get(pk=self.user2_with_basic_access.pk)

        # when (User logs in and opens the profile page)
        self.app.set_user(user=self.user2_with_basic_access)
        response = self.app.get(url=reverse(viewname="aa_forum:profile_index"))

        # then (Right template should be loaded and UserProfile object created)
        self.assertTemplateUsed(
            response=response, template_name="aa_forum/view/profile/index.html"
        )

        user_profile = UserProfile.objects.get(pk=self.user2_with_basic_access.pk)
        self.assertEqual(first=user_profile.pk, second=self.user2_with_basic_access.pk)

    def test_should_update_user_profile(self):
        """
        Test should update a user profile

        :return:
        :rtype:
        """

        # given
        self.app.set_user(user=self.user2_with_basic_access)
        page = self.app.get(url=reverse(viewname="aa_forum:profile_index"))
        user_profile = UserProfile.objects.get(pk=self.user2_with_basic_access.pk)

        # when
        form = page.forms["aa-forum-form-userprofile-modify"]
        form["signature"] = "What is dark matter?"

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
            response=response, template_name="aa_forum/view/profile/index.html"
        )

        user_profile_updated = UserProfile.objects.get(
            pk=self.user2_with_basic_access.pk
        )

        self.assertEqual(first=user_profile.signature, second="")
        self.assertEqual(
            first=user_profile_updated.signature, second="What is dark matter?"
        )

    def test_should_throw_error_for_too_long_signature(self):
        """
        Test should throw an error because the signature is too long

        :return:
        :rtype:
        """

        # given
        max_signature_length = Setting.objects.get_setting(
            setting_key=Setting.Field.USERSIGNATURELENGTH
        )
        signature = fake.text(max_signature_length * 2)

        self.app.set_user(user=self.user2_with_basic_access)
        page = self.app.get(url=reverse(viewname="aa_forum:profile_index"))

        # when
        form = page.forms["aa-forum-form-userprofile-modify"]
        form["signature"] = signature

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

        # then
        self.assertEqual(first=max_signature_length, second=750)
        self.assertGreater(a=len(signature), b=max_signature_length)

        page = form.submit()
        messages = list(page.context["messages"])

        expected_message = (
            "<h4>Error!</h4><p>Something went wrong, please check your input.</p>"
        )
        self.assertEqual(first=len(messages), second=1)
        self.assertEqual(first=str(messages[0]), second=expected_message)

    def test_should_throw_error_for_invalid_url(self):
        """
        Test should throw an error because the URL is invalid

        :return:
        :rtype:
        """

        # given
        self.app.set_user(user=self.user2_with_basic_access)
        page = self.app.get(url=reverse(viewname="aa_forum:profile_index"))

        # when
        form = page.forms["aa-forum-form-userprofile-modify"]
        form["website_url"] = "foobar"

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

        # then
        page = form.submit()
        messages = list(page.context["messages"])

        expected_message = (
            "<h4>Error!</h4><p>Something went wrong, please check your input.</p>"
        )
        self.assertEqual(first=len(messages), second=1)
        self.assertEqual(first=str(messages[0]), second=expected_message)

    def test_should_return_valid_url(self):
        """
        Test should return a valid URL

        :return:
        :rtype:
        """

        # given
        self.app.set_user(user=self.user2_with_basic_access)
        page = self.app.get(url=reverse(viewname="aa_forum:profile_index"))

        # when
        form = page.forms["aa-forum-form-userprofile-modify"]
        form["website_url"] = "https://test.com"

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
            response=page, template_name="aa_forum/view/profile/index.html"
        )
        user_profile_updated = UserProfile.objects.get(
            pk=self.user2_with_basic_access.pk
        )
        self.assertEqual(
            first=user_profile_updated.website_url, second="https://test.com"
        )

    def test_should_return_correct_model_string(self):
        """
        Test should return correct model string

        :return:
        :rtype:
        """

        # given
        self.app.set_user(user=self.user2_with_basic_access)
        self.app.get(url=reverse(viewname="aa_forum:profile_index"))
        user_profile = UserProfile.objects.get(pk=self.user2_with_basic_access.pk)

        # then
        self.assertEqual(
            first=str(user_profile),
            second=f"Forum user profile: {self.user2_with_basic_access}",
        )

    def test_should_set_discord_dm_on_new_personal_message_to_true(self):
        """
        Test should set discord_dm_on_new_personal_message to True

        :return:
        :rtype:
        """

        # given
        self.app.set_user(user=self.user2_with_basic_access)
        page = self.app.get(url=reverse(viewname="aa_forum:profile_index"))

        # when
        form = page.forms["aa-forum-form-userprofile-modify"]
        form["discord_dm_on_new_personal_message"] = True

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
            response=page, template_name="aa_forum/view/profile/index.html"
        )

        user_profile_updated = UserProfile.objects.get(
            pk=self.user2_with_basic_access.pk
        )

        self.assertTrue(expr=user_profile_updated.discord_dm_on_new_personal_message)

    def test_should_set_discord_dm_on_new_personal_message_to_false(self):
        """
        Test should set discord_dm_on_new_personal_message to False

        :return:
        :rtype:
        """

        # given
        self.app.set_user(user=self.user2_with_basic_access)
        page = self.app.get(url=reverse(viewname="aa_forum:profile_index"))

        # when
        form = page.forms["aa-forum-form-userprofile-modify"]
        form["discord_dm_on_new_personal_message"] = ""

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
            response=page, template_name="aa_forum/view/profile/index.html"
        )

        user_profile_updated = UserProfile.objects.get(
            pk=self.user2_with_basic_access.pk
        )

        self.assertFalse(expr=user_profile_updated.discord_dm_on_new_personal_message)
