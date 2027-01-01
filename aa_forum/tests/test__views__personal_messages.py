"""
Integration tests for the Forum app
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

# AA Forum
from aa_forum.models import PersonalMessage
from aa_forum.tests.fixtures.randomise import random_id

fake = Faker()


class TestPersonalMessageUI(WebTest):  # pylint: disable=too-many-public-methods
    """
    Tests for the Personal Message UI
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

    def test_should_show_messages_inbox(self):
        """
        Test should show personal messages inbox

        :return:
        :rtype:
        """

        # given
        self.app.set_user(user=self.user_with_basic_access)

        # when
        page = self.app.get(url=reverse(viewname="aa_forum:personal_messages_inbox"))

        # then
        self.assertTemplateUsed(
            response=page, template_name="aa_forum/view/personal-messages/inbox.html"
        )

    def test_should_not_show_messages_inbox(self):
        """
        Test should not show personal messages inbox

        :return:
        :rtype:
        """

        # given
        self.app.set_user(user=self.user_without_access)

        # when
        page = self.app.get(url=reverse(viewname="aa_forum:personal_messages_inbox"))

        # then
        self.assertRedirects(
            response=page,
            expected_url="/account/login/?next=/forum/-/personal-messages/inbox/",
        )

    def test_should_show_messages_new_message(self):
        """
        Test should show personal messages - new message

        :return:
        :rtype:
        """

        # given
        self.app.set_user(user=self.user_with_basic_access)

        # when
        page = self.app.get(
            url=reverse(viewname="aa_forum:personal_messages_new_message")
        )

        # then
        self.assertTemplateUsed(
            response=page,
            template_name="aa_forum/view/personal-messages/new-message.html",
        )

    def test_should_not_show_messages_new_messages(self):
        """
        Test should not show personal messages - new message

        :return:
        :rtype:
        """

        # given
        self.app.set_user(user=self.user_without_access)

        # when
        page = self.app.get(
            url=reverse(viewname="aa_forum:personal_messages_new_message")
        )

        # then
        self.assertRedirects(
            response=page,
            expected_url="/account/login/?next=/forum/-/personal-messages/new-message/",
        )

    def test_should_show_messages_new_sent_messages(self):
        """
        Test should show personal messages - sent messages

        :return:
        :rtype:
        """

        # given
        self.app.set_user(user=self.user_with_basic_access)

        # when
        page = self.app.get(
            url=reverse(viewname="aa_forum:personal_messages_sent_messages")
        )

        # then
        self.assertTemplateUsed(
            response=page,
            template_name="aa_forum/view/personal-messages/sent-messages.html",
        )

    def test_should_not_show_messages_sent_messages(self):
        """
        Test should not show personal messages - sent messages

        :return:
        :rtype:
        """

        # given
        self.app.set_user(user=self.user_without_access)

        # when
        page = self.app.get(
            url=reverse(viewname="aa_forum:personal_messages_sent_messages")
        )

        # then
        self.assertRedirects(
            response=page,
            expected_url="/account/login/?next=/forum/-/personal-messages/sent-messages/",
        )

    def test_should_send_personal_message(self):
        """
        Test should send a personal message

        :return:
        :rtype:
        """

        # given
        self.app.set_user(user=self.user_with_basic_access)
        page = self.app.get(
            url=reverse(viewname="aa_forum:personal_messages_new_message")
        )

        # when
        form = page.forms["aa-forum-form-new-personal-message"]
        form["recipient"] = self.user2_with_basic_access.pk
        form["subject"] = "Foobar"
        form["message"] = "Barfoo"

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
            response=page, template_name="aa_forum/view/personal-messages/inbox.html"
        )

        personal_message = PersonalMessage.objects.last()

        self.assertEqual(
            first=personal_message.sender, second=self.user_with_basic_access
        )
        self.assertEqual(
            first=personal_message.recipient, second=self.user2_with_basic_access
        )
        self.assertEqual(first=personal_message.subject, second="Foobar")
        self.assertEqual(first=personal_message.message, second="Barfoo")

    def test_should_not_send_personal_message_ad_rais_an_error_due_to_empty_recipient(
        self,
    ):
        """
        Test should not send a personal message and raise an error because of empty recipient

        :return:
        :rtype:
        """

        # given
        self.app.set_user(user=self.user_with_basic_access)
        page = self.app.get(
            url=reverse(viewname="aa_forum:personal_messages_new_message")
        )

        # when
        form = page.forms["aa-forum-form-new-personal-message"]
        form["subject"] = "Foobar"
        form["message"] = "Foobar"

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
            template_name="aa_forum/view/personal-messages/new-message.html",
        )

        messages = list(page.context["messages"])

        expected_message = (
            "<h4>Error!</h4><p>Something went wrong, please check your input.</p>"
        )
        self.assertEqual(first=len(messages), second=1)
        self.assertEqual(first=str(messages[0]), second=expected_message)

    def test_should_not_send_personal_message_and_raise_an_error_due_to_empty_subject(
        self,
    ):
        """
        Test should not send a personal message and raise an error because of an empty subject

        :return:
        :rtype:
        """

        # given
        self.app.set_user(user=self.user_with_basic_access)
        page = self.app.get(
            url=reverse(viewname="aa_forum:personal_messages_new_message")
        )

        # when
        form = page.forms["aa-forum-form-new-personal-message"]
        form["recipient"] = self.user2_with_basic_access.pk
        form["message"] = "Foobar"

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
            template_name="aa_forum/view/personal-messages/new-message.html",
        )

        messages = list(page.context["messages"])

        expected_message = (
            "<h4>Error!</h4><p>Something went wrong, please check your input.</p>"
        )
        self.assertEqual(first=len(messages), second=1)
        self.assertEqual(first=str(messages[0]), second=expected_message)

    def test_should_not_send_personal_message_and_raise_an_error_due_to_empty_message(
        self,
    ):
        """
        Test should not send a personal message and raise an error because of an empty message

        :return:
        :rtype:
        """

        # given
        self.app.set_user(user=self.user_with_basic_access)
        page = self.app.get(
            url=reverse(viewname="aa_forum:personal_messages_new_message")
        )

        # when
        form = page.forms["aa-forum-form-new-personal-message"]
        form["recipient"] = self.user2_with_basic_access.pk
        form["subject"] = "Foobar"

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
            template_name="aa_forum/view/personal-messages/new-message.html",
        )

        messages = list(page.context["messages"])

        expected_message = (
            "<h4>Error!</h4><p>Something went wrong, please check your input.</p>"
        )
        self.assertEqual(first=len(messages), second=1)
        self.assertEqual(first=str(messages[0]), second=expected_message)

    def test_should_return_empty_response_for_template_for_ajax_read_message_with_get(
        self,
    ):
        """
        Test should return empty response for template for ajax_read_message with GET

        :return:
        :rtype:
        """

        # given
        self.app.set_user(user=self.user_with_basic_access)

        # when
        page = self.app.get(
            url=reverse(
                viewname="aa_forum:personal_messages_ajax_read_message", args=["inbox"]
            )
        )

        # then
        self.assertEqual(first=page.status_code, second=HTTPStatus.NO_CONTENT)

    def test_should_fail_silently_for_ajax_read_message_with_no_post_data(
        self,
    ):
        """
        Test should fail silently for ajax_read_message with no POST data

        :return:
        :rtype:
        """

        # given
        self.client.force_login(user=self.user_with_basic_access)

        # when
        page = self.client.post(
            path=reverse(
                viewname="aa_forum:personal_messages_ajax_read_message", args=["inbox"]
            ),
        )

        # then
        self.assertEqual(first=page.status_code, second=HTTPStatus.NO_CONTENT)

    def test_should_fail_silently_when_ajax_read_message_missing_required_key(
        self,
    ) -> None:
        self.client.force_login(user=self.user_with_basic_access)

        response = self.client.post(
            path=reverse(
                viewname="aa_forum:personal_messages_ajax_read_message",
                args=["inbox"],
            ),
            data=json.dumps({"sender": 1, "recipient": 1}),
            content_type="application/json",
        )

        self.assertEqual(first=response.status_code, second=HTTPStatus.NO_CONTENT)

    def test_should_not_return_inbox_message_when_recipient_and_user_dont_match(
        self,
    ):
        """
        Test should not return an inbox message when the recipient and user don't match
        and return empty response HTTP code

        :return:
        :rtype:
        """

        # given
        self.client.force_login(user=self.user_with_basic_access)

        # when
        page = self.client.post(
            path=reverse(
                viewname="aa_forum:personal_messages_ajax_read_message", args=["inbox"]
            ),
            data=json.dumps({"sender": 1, "recipient": 1, "message": 1}),
            content_type="application/json",
        )

        # then
        self.assertEqual(first=page.status_code, second=HTTPStatus.NO_CONTENT)

    def test_should_not_return_inbox_message_when_message_doesnt_exist(
        self,
    ):
        """
        Test should not return an inbox message when the message doesn't exist
        and return empty response HTTP code

        :return:
        :rtype:
        """

        # given
        self.client.force_login(user=self.user_with_basic_access)

        # when
        page = self.client.post(
            path=reverse(
                viewname="aa_forum:personal_messages_ajax_read_message", args=["inbox"]
            ),
            data=json.dumps(
                {"sender": 1, "recipient": self.user_with_basic_access.pk, "message": 1}
            ),
            content_type="application/json",
        )

        # then
        self.assertEqual(first=page.status_code, second=HTTPStatus.NO_CONTENT)

    def test_should_return_inbox_message(self):
        """
        Test should return an inbox message

        :return:
        :rtype:
        """

        # given
        PersonalMessage(
            subject="Test Message",
            sender=self.user2_with_basic_access,
            recipient=self.user_with_basic_access,
            message="FOOBAR",
        ).save()
        message = PersonalMessage.objects.last()
        self.client.force_login(user=self.user_with_basic_access)

        # when
        page = self.client.post(
            path=reverse(
                viewname="aa_forum:personal_messages_ajax_read_message", args=["inbox"]
            ),
            data=json.dumps(
                {
                    "sender": self.user2_with_basic_access.pk,
                    "recipient": self.user_with_basic_access.pk,
                    "message": message.pk,
                }
            ),
            content_type="application/json",
        )

        # then
        self.assertEqual(first=page.status_code, second=HTTPStatus.OK)
        self.assertTemplateUsed(
            response=page,
            template_name="aa_forum/ajax-render/personal-messages/message.html",
        )

    def test_should_return_sent_item_message(self):
        """
        Test should return a sent item message

        :return:
        :rtype:
        """

        # given
        PersonalMessage(
            subject="Test Message",
            sender=self.user2_with_basic_access,
            recipient=self.user_with_basic_access,
            message="FOOBAR",
        ).save()
        message = PersonalMessage.objects.last()
        self.client.force_login(user=self.user2_with_basic_access)

        # when
        page = self.client.post(
            path=reverse(
                viewname="aa_forum:personal_messages_ajax_read_message",
                args=["sent-messages"],
            ),
            data=json.dumps(
                {
                    "sender": self.user2_with_basic_access.pk,
                    "recipient": self.user_with_basic_access.pk,
                    "message": message.pk,
                }
            ),
            content_type="application/json",
        )

        # then
        self.assertEqual(first=page.status_code, second=HTTPStatus.OK)
        self.assertTemplateUsed(
            response=page,
            template_name="aa_forum/ajax-render/personal-messages/message.html",
        )

    def test_should_mark_message_as_read(self):
        """
        Test should mark a message as read

        :return:
        :rtype:
        """

        # given
        PersonalMessage(
            subject="Test Message",
            sender=self.user2_with_basic_access,
            recipient=self.user_with_basic_access,
            message="FOOBAR",
        ).save()
        message_sent = PersonalMessage.objects.last()
        self.client.force_login(user=self.user_with_basic_access)

        # when
        page = self.client.post(
            path=reverse(
                viewname="aa_forum:personal_messages_ajax_read_message", args=["inbox"]
            ),
            data=json.dumps(
                {
                    "sender": self.user2_with_basic_access.pk,
                    "recipient": self.user_with_basic_access.pk,
                    "message": message_sent.pk,
                }
            ),
            content_type="application/json",
        )

        # then
        message_returned = PersonalMessage.objects.get(
            sender=self.user2_with_basic_access,
            recipient=self.user_with_basic_access,
            pk=message_sent.pk,
        )
        self.assertEqual(first=page.status_code, second=HTTPStatus.OK)
        self.assertTemplateUsed(
            response=page,
            template_name="aa_forum/ajax-render/personal-messages/message.html",
        )
        self.assertTrue(message_returned.is_read)

    def test_should_return_inbox_message_unread_count(self):
        """
        Test should return the unread messages count

        :return:
        :rtype:
        """

        # given
        PersonalMessage(
            subject="Test Message",
            sender=self.user2_with_basic_access,
            recipient=self.user_with_basic_access,
            message="FOOBAR",
        ).save()
        self.client.force_login(user=self.user_with_basic_access)

        # when
        response = self.client.post(
            path=reverse(
                viewname="aa_forum:personal_messages_ajax_unread_messages_count"
            ),
        )

        # then
        self.assertEqual(first=response.status_code, second=HTTPStatus.OK)
        self.assertJSONEqual(
            raw=str(response.content, encoding="utf8"),
            expected_data={"unread_messages_count": 1},
        )

    def test_should_remove_inbox_message(self):
        """
        Test should mark an inbox message as deleted_by_recipient

        :return:
        :rtype:
        """

        # given
        message = PersonalMessage(
            subject="Test Message",
            sender=self.user2_with_basic_access,
            recipient=self.user_with_basic_access,
            message="FOOBAR",
        )
        message.save()

        self.client.force_login(user=self.user_with_basic_access)

        # when
        response = self.client.get(
            path=reverse(
                viewname="aa_forum:personal_messages_message_delete",
                args=["inbox", message.pk],
            ),
        )

        # then
        message_removed = PersonalMessage.objects.get(pk=message.pk)
        self.assertTrue(expr=message_removed.deleted_by_recipient)
        self.assertRedirects(
            response=response,
            expected_url="/forum/-/personal-messages/inbox/",
            status_code=HTTPStatus.FOUND,
        )

    def test_should_delete_inbox_message(self):
        """
        Test should delete an inbox message

        :return:
        :rtype:
        """

        # given
        message = PersonalMessage(
            subject="Test Message",
            sender=self.user2_with_basic_access,
            recipient=self.user_with_basic_access,
            message="FOOBAR",
            deleted_by_sender=True,
        )
        message.save()

        self.client.force_login(user=self.user_with_basic_access)

        # when
        response = self.client.get(
            path=reverse(
                viewname="aa_forum:personal_messages_message_delete",
                args=["inbox", message.pk],
            ),
        )

        # then
        self.assertRedirects(
            response=response,
            expected_url="/forum/-/personal-messages/inbox/",
            status_code=HTTPStatus.FOUND,
        )

        with self.assertRaises(expected_exception=PersonalMessage.DoesNotExist):
            PersonalMessage.objects.get(pk=message.pk)

    def test_should_not_delete_inbox_message_and_redirect(self):
        """
        Test should not delete an inbox message and throw an error message

        :return:
        :rtype:
        """

        # given
        message = PersonalMessage(
            subject="Test Message",
            sender=self.user2_with_basic_access,
            recipient=self.user_with_basic_access,
            message="FOOBAR",
            deleted_by_sender=True,
        )
        message.save()

        self.client.force_login(user=self.user2_with_basic_access)

        # when
        response = self.client.get(
            path=reverse(
                viewname="aa_forum:personal_messages_message_delete",
                args=["inbox", message.pk],
            ),
        )

        # then
        self.assertTrue(expr=PersonalMessage.objects.get(pk=message.pk))
        self.assertEqual(first=response.status_code, second=HTTPStatus.FOUND)
        self.assertRedirects(
            response=response,
            expected_url="/forum/-/personal-messages/inbox/",
            status_code=HTTPStatus.FOUND,
        )

    def test_should_remove_sent_message(self):
        """
        Test should mark a sent message as deleted_by_sender

        :return:
        :rtype:
        """

        # given
        message = PersonalMessage(
            subject="Test Message",
            sender=self.user2_with_basic_access,
            recipient=self.user_with_basic_access,
            message="FOOBAR",
        )
        message.save()

        self.client.force_login(user=self.user2_with_basic_access)

        # when
        response = self.client.get(
            path=reverse(
                viewname="aa_forum:personal_messages_message_delete",
                args=["sent-messages", message.pk],
            ),
        )

        # then
        message_removed = PersonalMessage.objects.get(pk=message.pk)
        self.assertTrue(expr=message_removed.deleted_by_sender)
        self.assertRedirects(
            response=response,
            expected_url="/forum/-/personal-messages/sent-messages/",
            status_code=HTTPStatus.FOUND,
        )

    def test_should_delete_sent_message(self):
        """
        Test should delete a sent message

        :return:
        :rtype:
        """

        # given
        message = PersonalMessage(
            subject="Test Message",
            sender=self.user2_with_basic_access,
            recipient=self.user_with_basic_access,
            message="FOOBAR",
            deleted_by_recipient=True,
        )
        message.save()

        self.client.force_login(user=self.user2_with_basic_access)

        # when
        response = self.client.get(
            path=reverse(
                viewname="aa_forum:personal_messages_message_delete",
                args=["sent-messages", message.pk],
            ),
        )

        # then
        self.assertRedirects(
            response=response,
            expected_url="/forum/-/personal-messages/sent-messages/",
            status_code=HTTPStatus.FOUND,
        )

        with self.assertRaises(expected_exception=PersonalMessage.DoesNotExist):
            PersonalMessage.objects.get(pk=message.pk)

    def test_should_not_delete_sent_message_and_redirect(self):
        """
        Test should not delete a sent message and throw an error message

        :return:
        :rtype:
        """

        # given
        message = PersonalMessage(
            subject="Test Message",
            sender=self.user2_with_basic_access,
            recipient=self.user_with_basic_access,
            message="FOOBAR",
            deleted_by_sender=True,
        )
        message.save()

        self.client.force_login(user=self.user_with_basic_access)

        # when
        response = self.client.get(
            path=reverse(
                viewname="aa_forum:personal_messages_message_delete",
                args=["sent-messages", message.pk],
            ),
        )

        # then
        self.assertTrue(expr=PersonalMessage.objects.get(pk=message.pk))
        self.assertEqual(first=response.status_code, second=HTTPStatus.FOUND)
        self.assertRedirects(
            response=response,
            expected_url="/forum/-/personal-messages/sent-messages/",
            status_code=HTTPStatus.FOUND,
        )

    def test_should_simply_redirect_because_wrong_url_parameter(self):
        """
        Test should simply redirect because of a wrong url parameter

        :return:
        :rtype:
        """

        # given
        self.client.force_login(user=self.user_with_basic_access)

        # when
        response = self.client.get(
            path=reverse(
                viewname="aa_forum:personal_messages_message_delete",
                args=["wrong-parameter", 9999],
            ),
        )

        # then
        self.assertEqual(first=response.status_code, second=HTTPStatus.FOUND)
        self.assertRedirects(
            response=response,
            expected_url="/forum/-/personal-messages/inbox/",
            status_code=HTTPStatus.FOUND,
        )

    def test_should_open_reply_view(self):
        """
        Test should show reply view

        :return:
        :rtype:
        """

        # given
        message = PersonalMessage(
            subject="Test Message",
            sender=self.user2_with_basic_access,
            recipient=self.user_with_basic_access,
            message="FOOBAR",
        )
        message.save()

        # when
        self.client.force_login(user=self.user_with_basic_access)
        response = self.client.get(
            path=reverse(
                viewname="aa_forum:personal_messages_message_reply", args=[message.pk]
            ),
        )

        # then
        self.assertEqual(first=response.status_code, second=HTTPStatus.OK)
        self.assertTemplateUsed(
            response=response,
            template_name="aa_forum/view/personal-messages/reply-message.html",
        )

    def test_should_not_open_reply_view(self):
        """
        Test should not show reply view because of the wrong user

        :return:
        :rtype:
        """

        # given
        message = PersonalMessage(
            subject="Test Message",
            sender=self.user2_with_basic_access,
            recipient=self.user_with_basic_access,
            message="FOOBAR",
        )
        message.save()

        # when
        self.client.force_login(user=self.user2_with_basic_access)
        response = self.client.get(
            path=reverse(
                viewname="aa_forum:personal_messages_message_reply", args=[message.pk]
            ),
        )

        # then
        self.assertEqual(first=response.status_code, second=HTTPStatus.FOUND)
        self.assertRedirects(
            response=response,
            expected_url="/forum/-/personal-messages/inbox/",
            status_code=HTTPStatus.FOUND,
        )

    def test_should_send_reply(self):
        """
        Test should send a reply to a personal message

        :return:
        :rtype:
        """

        # given
        message = PersonalMessage(
            subject="Test Message",
            sender=self.user2_with_basic_access,
            recipient=self.user_with_basic_access,
            message="FOOBAR",
        )
        message.save()

        # when
        self.app.set_user(user=self.user_with_basic_access)
        page = self.app.get(
            url=reverse(
                viewname="aa_forum:personal_messages_message_reply", args=[message.pk]
            ),
        )

        form = page.forms["aa-forum-form-new-personal-message-reply"]
        form["message"] = "BARFOO"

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
        reply = PersonalMessage.objects.last()
        self.assertEqual(first=response.status_code, second=HTTPStatus.OK)
        self.assertEqual(first=reply.subject, second="Re: Test Message")
        self.assertEqual(first=reply.message, second="BARFOO")
        self.assertEqual(first=reply.sender, second=self.user_with_basic_access)
        self.assertEqual(first=reply.recipient, second=self.user2_with_basic_access)
        self.assertTemplateUsed(
            response=response,
            template_name="aa_forum/view/personal-messages/inbox.html",
        )

    def test_should_not_send_reply_with_missing_form_field(self):
        """
        Test should not send a reply to a personal message because of a missing form field

        :return:
        :rtype:
        """

        # given
        message = PersonalMessage(
            subject="Test Message",
            sender=self.user2_with_basic_access,
            recipient=self.user_with_basic_access,
            message="FOOBAR",
        )
        message.save()

        # when
        self.app.set_user(user=self.user_with_basic_access)
        page = self.app.get(
            url=reverse(
                viewname="aa_forum:personal_messages_message_reply", args=[message.pk]
            ),
        )

        form = page.forms["aa-forum-form-new-personal-message-reply"]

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

        response = form.submit()

        # then
        self.assertEqual(first=response.status_code, second=HTTPStatus.OK)
        expected_message = (
            "<h4>Error!</h4><p>Something went wrong, please check your input.</p>"
        )
        messages = list(response.context["messages"])
        self.assertEqual(first=len(messages), second=1)
        self.assertEqual(first=str(messages[0]), second=expected_message)

    def test_should_change_topic_on_reply(self):
        """
        Test should add another "Re:" to the topic on reply

        :return:
        :rtype:
        """

        # given
        message = PersonalMessage(
            subject="Test Message",
            sender=self.user2_with_basic_access,
            recipient=self.user_with_basic_access,
            message="FOOBAR",
        )
        message.save()

        # when
        self.app.set_user(user=self.user_with_basic_access)
        page = self.app.get(
            url=reverse(
                viewname="aa_forum:personal_messages_message_reply", args=[message.pk]
            ),
        )

        form = page.forms["aa-forum-form-new-personal-message-reply"]
        form["message"] = "BARFOO"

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
        reply = PersonalMessage.objects.last()
        self.assertEqual(first=response.status_code, second=HTTPStatus.OK)
        self.assertEqual(first=reply.subject, second="Re: Test Message")

    def test_should_not_change_topic_on_reply(self):
        """
        Test should not add another "Re:" to the topic on reply

        :return:
        :rtype:
        """

        # given
        message = PersonalMessage(
            subject="Re: Test Message",
            sender=self.user2_with_basic_access,
            recipient=self.user_with_basic_access,
            message="FOOBAR",
        )
        message.save()

        # when
        self.app.set_user(user=self.user_with_basic_access)
        page = self.app.get(
            url=reverse(
                viewname="aa_forum:personal_messages_message_reply", args=[message.pk]
            ),
        )

        form = page.forms["aa-forum-form-new-personal-message-reply"]
        form["message"] = "BARFOO"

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
        reply = PersonalMessage.objects.last()
        self.assertEqual(first=response.status_code, second=HTTPStatus.OK)
        self.assertEqual(first=reply.subject, second="Re: Test Message")
