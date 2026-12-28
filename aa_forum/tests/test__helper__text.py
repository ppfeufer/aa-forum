"""
Test for the helpers
"""

# Alliance Auth
from allianceauth.utils.testing import NoSocketsTestCase

# AA Forum
from aa_forum.helper.text import get_first_image_url_from_text, string_cleanup


class TestHelperText(NoSocketsTestCase):
    """
    Testing the text helpers
    """

    def test_should_return_cleaned_string(self):
        """
        Test should return cleaned string

        :return:
        :rtype:
        """

        # given
        string = (
            'this is a script test. <script type="text/javascript">alert('
            "'test')</script>and this is style test. <style>.MathJax, "
            ".MathJax_Message, .MathJax_Preview{display: none}</style>end tests."
        )

        # when
        cleaned_string = string_cleanup(string=string)

        # then
        self.assertIn(
            member="this is a script test. and this is style test. end tests.",
            container=cleaned_string,
        )

    def test_should_reject_stored_xss_payloads(self):
        """
        Test should reject stored XSS payloads by removing disallowed elements, attributes, and protocols.

        :return: The cleaned string with disallowed elements removed.
        """

        string = (
            '<img src="x" onerror="alert(1)">'
            '<a href="javascript:alert(1)" onclick="alert(2)">Link</a>'
            '<iframe src="https://example.com"></iframe>'
            '<svg onload="alert(3)"></svg>'
            '<p style="color:red" onclick="alert(4)">Safe text</p>'
        )

        cleaned_string = string_cleanup(string=string)

        self.assertNotIn("onerror", cleaned_string)
        self.assertNotIn("onclick", cleaned_string)
        self.assertNotIn("javascript:", cleaned_string)
        self.assertNotIn("iframe", cleaned_string)
        self.assertNotIn("svg", cleaned_string)
        self.assertNotIn("style=", cleaned_string)
        self.assertIn("Safe text", cleaned_string)

    def test_should_return_none_for_get_image_url(self):
        """
        Test should return none for get_image_url because there is none

        :return:
        :rtype:
        """

        text = (
            "Lorem ipsum dolor sit amet, consectetur adipiscing elit. Mauris "
            "vehicula viverra diam at ultrices. Donec accumsan metus vitae sapien "
            "malesuada, quis molestie quam euismod. Vestibulum malesuada non felis "
            "id pellentesque. Proin in sollicitudin massa. Vestibulum vitae ante "
            "quis dolor placerat feugiat. Praesent id gravida nulla, sed malesuada "
            "arcu. Fusce eu erat feugiat, tincidunt dolor varius, tincidunt velit. "
            "Mauris iaculis elit luctus nunc scelerisque mollis. Etiam imperdiet "
            "mi lacus, at sodales eros aliquet a. Maecenas pretium, odio et "
            "ultricies venenatis, nisl dui volutpat dui, vitae feugiat turpis "
            "dolor vel nisi. Mauris consequat, nulla id mattis ullamcorper, "
            "enim elit convallis erat, eget tempor velit mauris ac nisl. Praesent "
            "sit amet facilisis purus, mattis dictum dolor. Nam id ex sollicitudin "
            "nulla dictum rutrum."
        )

        image_url = get_first_image_url_from_text(text=text)

        self.assertIsNone(obj=image_url)

    def test_should_return_none_for_get_image_url_2(self):
        """
        Test should return none for get_image_url because it's invalid

        :return:
        :rtype:
        """

        text = (
            'Lorem ipsum dolor sit amet, <img src="consectetur adipiscing elit">. Mauris '
            "vehicula viverra diam at ultrices. Donec accumsan metus vitae sapien "
            "malesuada, quis molestie quam euismod. Vestibulum malesuada non felis "
            "id pellentesque. Proin in sollicitudin massa. Vestibulum vitae ante "
            "quis dolor placerat feugiat. Praesent id gravida nulla, sed malesuada "
            "arcu. Fusce eu erat feugiat, tincidunt dolor varius, tincidunt velit. "
            "Mauris iaculis elit luctus nunc scelerisque mollis. Etiam imperdiet "
            "mi lacus, at sodales eros aliquet a. Maecenas pretium, odio et "
            "ultricies venenatis, nisl dui volutpat dui, vitae feugiat turpis "
            "dolor vel nisi. Mauris consequat, nulla id mattis ullamcorper, "
            "enim elit convallis erat, eget tempor velit mauris ac nisl. Praesent "
            "sit amet facilisis purus, mattis dictum dolor. Nam id ex sollicitudin "
            "nulla dictum rutrum."
        )

        image_url = get_first_image_url_from_text(text=text)

        self.assertIsNone(obj=image_url)

    def test_should_return_first_image_url_for_get_image_url(self):
        """
        Test should return first image URL for get_image_url

        :return:
        :rtype:
        """

        text = (
            'Lorem ipsum dolor sit amet, <img src="https://test.de/foobar.jpg">. Mauris '
            "vehicula viverra diam at ultrices. Donec accumsan metus vitae sapien "
            "malesuada, quis molestie quam euismod. Vestibulum malesuada non felis "
            "id pellentesque. Proin in sollicitudin massa. Vestibulum vitae ante "
            "quis dolor placerat feugiat. Praesent id gravida nulla, sed malesuada "
            "arcu. Fusce eu erat feugiat, tincidunt dolor varius, tincidunt velit. "
            "Mauris iaculis elit luctus nunc scelerisque mollis. Etiam imperdiet "
            'mi lacus, at sodales eros <img src="https://test.de/barfoo.jpg"> aliquet '
            "a. Maecenas pretium, odio et ultricies venenatis, nisl dui volutpat dui, "
            "vitae feugiat turpis dolor vel nisi. Mauris consequat, nulla id mattis "
            "ullamcorper, enim elit convallis erat, eget tempor velit mauris ac nisl. "
            "Praesent sit amet facilisis purus, mattis dictum dolor. Nam id ex "
            "sollicitudin nulla dictum rutrum. "
        )

        image_url = get_first_image_url_from_text(text=text)

        self.assertEqual(first=image_url, second="https://test.de/foobar.jpg")
