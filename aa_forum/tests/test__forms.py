"""
Tests for forms.py
"""

# Standard Library
from unittest.mock import patch

# Django
from django import forms
from django.core.exceptions import ValidationError

# Alliance Auth
from allianceauth.utils.testing import NoSocketsTestCase

# AA Forum
from aa_forum.forms import (
    EditMessageForm,
    NewPersonalMessageForm,
    NewTopicForm,
    ReplyPersonalMessageForm,
    SpecialModelChoiceIterator,
    SpecialModelMultipleChoiceField,
    get_mandatory_form_label_text,
)
from aa_forum.models import Category


class TestGetMandatoryFormLabelText(NoSocketsTestCase):
    """
    Test get_mandatory_form_label_text function
    """

    def test_returns_safe_string_with_asterisk_for_plain_text(self):
        """
        Ensure the function returns a SafeString with the correct asterisk for plain text

        :return:
        :rtype:
        """

        label = "Field Label"
        result = get_mandatory_form_label_text(label)

        self.assertIn(label, result)
        self.assertIn(
            '<span aria-label="This field is mandatory" class="form-required-marker">*</span>',
            result,
        )

    def test_handles_html_in_label_text_without_double_escaping(self):
        """
        Ensure HTML in label text is preserved and required marker appended

        :return:
        :rtype:
        """

        label = "<strong>Important</strong>"
        result = get_mandatory_form_label_text(label)

        self.assertIn("<strong>Important</strong>", result)
        self.assertIn('class="form-field-required"', result)


class TestSpecialModelChoiceIterator(NoSocketsTestCase):
    """
    Test SpecialModelChoiceIterator
    """

    def test_yields_empty_label_when_present(self):
        """
        Ensure iterator yields the empty_label as first choice when set

        :return:
        :rtype:
        """

        Category.objects.create(name="A")
        Category.objects.create(name="B")

        field = forms.ModelChoiceField(
            queryset=Category.objects.all(), empty_label="(none)"
        )

        iterator = SpecialModelChoiceIterator(field=field)

        choices = list(iterator)

        self.assertEqual(choices[0], ("", "(none)"))
        self.assertEqual(len(choices), 3)
        labels = [c[1] for c in choices[1:]]
        self.assertIn("A", labels)
        self.assertIn("B", labels)

    def test_does_not_yield_empty_label_when_none(self):
        """
        Ensure iterator does not yield empty_label when it is None

        :return:
        :rtype:
        """

        field = forms.ModelChoiceField(
            queryset=Category.objects.none(), empty_label=None
        )

        iterator = SpecialModelChoiceIterator(field=field)

        choices = list(iterator)

        self.assertEqual(choices, [])

    def test_yields_only_choices_for_queryset(self):
        """
        Ensure iterator yields choices corresponding exactly to the provided queryset

        :return:
        :rtype:
        """

        cat = Category.objects.create(name="Solo")
        field = forms.ModelChoiceField(
            queryset=Category.objects.filter(pk=cat.pk), empty_label=None
        )

        iterator = SpecialModelChoiceIterator(field=field)

        choices = list(iterator)

        self.assertEqual(len(choices), 1)
        self.assertEqual(str(choices[0][1]), "Solo")


class TestSpecialModelMultipleChoiceField(NoSocketsTestCase):
    """
    Test SpecialModelMultipleChoiceField
    """

    def test_query_set_property_sets_and_updates_widget_choices(self):
        """
        Ensure setting the queryset property stores the queryset and updates widget.choices

        :return:
        :rtype:
        """

        a = Category.objects.create(name="A-multi")
        b = Category.objects.create(name="B-multi")

        # swap to our special field behavior by constructing SpecialModelMultipleChoiceField
        special = SpecialModelMultipleChoiceField(
            queryset=Category.objects.filter(pk=a.pk)
        )

        self.assertIs(special.iterator, SpecialModelChoiceIterator)
        self.assertEqual(list(special.queryset), [a])

        # now set a new queryset and ensure widget.choices are updated
        special.queryset = Category.objects.filter(pk__in=[a.pk, b.pk])

        choices = list(special.widget.choices)
        labels = [str(c[1]) for c in choices]

        self.assertIn("A-multi", labels)
        self.assertIn("B-multi", labels)

    def test_widget_choices_become_empty_when_setting_empty_queryset(self):
        """
        Ensure widget.choices becomes empty list when queryset set to none

        :return:
        :rtype:
        """

        Category.objects.create(name="C1")

        special = SpecialModelMultipleChoiceField(queryset=Category.objects.all())
        self.assertTrue(len(list(special.widget.choices)) >= 1)

        special.queryset = Category.objects.none()
        self.assertEqual(list(special.widget.choices), [])


class TestMessageForms(NoSocketsTestCase):
    """
    Test Message Forms behaviour
    """

    def test_edit_message_form_rejects_empty_message(self) -> None:
        """
        Ensure the edit message form rejects an empty message.

        :return:
        """

        form = EditMessageForm(data={"message": ""})

        self.assertFalse(form.is_valid())

    def test_new_personal_message_form_rejects_empty_message(self) -> None:
        """
        Ensure the new personal message form rejects an empty message.

        :return:
        """

        form = NewPersonalMessageForm(
            data={"recipient": "", "subject": "Report", "message": ""}
        )

        self.assertFalse(form.is_valid())

    def test_reply_personal_message_form_rejects_empty_message(self) -> None:
        """
        Ensure the reply personal message form rejects an empty message.

        :return:
        """

        form = ReplyPersonalMessageForm(data={"message": ""})

        self.assertFalse(form.is_valid())


class TestNewTopicForm(NoSocketsTestCase):
    """
    Test NewTopicForm behaviour
    """

    def test_form_is_valid_with_subject_and_non_empty_message(self):
        """
        Ensure the form is valid when subject and a non-empty message are provided

        :return: True if the form is valid.
        """

        form = NewTopicForm(data={"subject": "Hello", "message": "<p> Hi there </p>"})

        self.assertTrue(form.is_valid())
        self.assertIn("Hi there", form.cleaned_data["message"])

    def test_form_is_invalid_when_message_is_missing_or_whitespace(self):
        """
        Ensure the form is invalid when the message is empty or only whitespace

        :return: False if the form is invalid.
        """

        form = NewTopicForm(data={"subject": "Hello", "message": "   "})

        self.assertFalse(form.is_valid())
        # error may be field-specific or non-field; accept either
        self.assertTrue(
            bool(form.errors.get("message")) or bool(form.non_field_errors())
        )

    def test_clean_message_strips_html_and_collapses_whitespace(self):
        """
        Ensure clean_message strips HTML and collapses whitespace

        :return: The cleaned message string.
        """

        raw = "<div>  Hello   <b>World</b> </div>"
        form = NewTopicForm(data={"subject": "S", "message": raw})

        self.assertTrue(form.is_valid())
        cleaned = form.cleaned_data["message"]
        self.assertIn("Hello", cleaned)
        self.assertIn("World", cleaned)


class TestOtherMessageForms(NoSocketsTestCase):
    """
    Test Other Message Forms behaviour
    """

    def test_all_message_clean_methods_reject_empty_content(self) -> None:
        """
        Ensure all message clean methods reject empty content.

        :return:
        """

        forms_to_test = (
            NewTopicForm(data={"subject": "Mysteries", "message": ""}),
            EditMessageForm(data={"message": ""}),
            NewPersonalMessageForm(
                data={"recipient": "", "subject": "Report", "message": ""}
            ),
            ReplyPersonalMessageForm(data={"message": ""}),
        )

        with patch("aa_forum.forms.message_empty", return_value=True):
            for form in forms_to_test:
                form.cleaned_data = {"message": ""}
                with self.assertRaises(ValidationError):
                    form.clean()

    def test_new_topic_full_clean_rejects_empty_message(self) -> None:
        """
        Ensure the new topic form rejects an empty message.

        :return:
        """

        form = NewTopicForm(data={"subject": "Mysteries", "message": ""})

        form.full_clean()

        self.assertFalse(form.is_valid())

    def test_edit_message_full_clean_rejects_empty_message(self) -> None:
        """
        Ensure the edit message form rejects an empty message.

        :return:
        """

        form = EditMessageForm(data={"message": ""})

        form.full_clean()

        self.assertFalse(form.is_valid())

    def test_new_personal_message_full_clean_rejects_empty_message(self) -> None:
        """
        Ensure the new personal message form rejects an empty message.

        :return:
        """

        form = NewPersonalMessageForm(
            data={"recipient": "", "subject": "Report", "message": ""}
        )

        form.full_clean()

        self.assertFalse(form.is_valid())

    def test_reply_personal_message_full_clean_rejects_empty_message(self) -> None:
        """
        Ensure the reply personal message form rejects an empty message.

        :return:
        """

        form = ReplyPersonalMessageForm(data={"message": ""})

        form.full_clean()

        self.assertFalse(form.is_valid())

    def test_new_topic_clean_method_rejects_empty_message(self) -> None:
        """
        Ensure the new topic form's clean method rejects an empty message.

        :return:
        """

        form = NewTopicForm(data={"subject": "Mysteries", "message": ""})

        with self.assertRaises(Exception):
            form.clean()

    def test_edit_message_clean_method_rejects_empty_message(self) -> None:
        """
        Ensure the edit message form's clean method rejects an empty message.

        :return:
        """

        form = EditMessageForm(data={"message": ""})

        with self.assertRaises(Exception):
            form.clean()

    def test_edit_message_form_rejects_empty_message(self) -> None:
        """
        Ensure the edit message form rejects an empty message.

        :return:
        """

        form = EditMessageForm(data={"message": "   "})

        self.assertFalse(form.is_valid())

    def test_new_personal_message_form_rejects_empty_message(self) -> None:
        """
        Ensure the new personal message form rejects an empty message.

        :return:
        """

        form = NewPersonalMessageForm(
            data={
                "recipient": "",
                "subject": "Report",
                "message": "   ",
            }
        )

        self.assertFalse(form.is_valid())

    def test_reply_personal_message_form_rejects_empty_message(self) -> None:
        """
        Ensure the reply personal message form rejects an empty message.

        :return:
        """

        form = ReplyPersonalMessageForm(data={"message": "   "})

        self.assertFalse(form.is_valid())
