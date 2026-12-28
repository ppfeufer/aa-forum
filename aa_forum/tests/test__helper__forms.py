"""
Test for the helpers
"""

# Standard Library
from unittest.mock import patch

# Django
from django.test import RequestFactory
from django.urls import reverse

# Alliance Auth
from allianceauth.utils.testing import NoSocketsTestCase

# AA Forum
from aa_forum.forms import NewCategoryForm
from aa_forum.helper.forms import message_form_errors


@patch("aa_forum.helper.forms.messages")
class TestHelperForms(NoSocketsTestCase):
    """
    Testing the form helpers
    """

    def setUp(self) -> None:
        """
        Setup the test case with a request factory.

        :return: None
        """

        self.factory = RequestFactory()

    def test_should_send_form_errors_as_messages(self, messages):
        """
        Test should send form errors as messages

        :param messages:
        :type messages:
        :return:
        :rtype:
        """

        # given
        form = NewCategoryForm({"name": "Dummy"})
        form.add_error(field="name", error="error message 1")
        form.add_error(field=None, error="error message 2")
        request = self.factory.get(path=reverse(viewname="aa_forum:forum_index"))

        # when
        message_form_errors(request=request, form=form)

        # then
        _, result = messages.error.call_args_list[0]
        self.assertIn(member="Error: error message 1", container=result["message"])
        _, result = messages.error.call_args_list[1]
        self.assertIn(member="Error: error message 2", container=result["message"])

    def test_should_do_nothing_when_form_has_no_errors(self, messages):
        """
        Test should do nothing when form has no errors

        :param messages:
        :type messages:
        :return:
        :rtype:
        """

        # given
        form = NewCategoryForm({"name": "Dummy"})
        request = self.factory.get(path=reverse(viewname="aa_forum:forum_index"))

        # when
        message_form_errors(request=request, form=form)

        # then
        self.assertFalse(expr=messages.error.called)
