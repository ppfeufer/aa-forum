"""
Test for the helpers
"""

# Alliance Auth
from allianceauth.tests.auth_utils import AuthUtils
from allianceauth.utils.testing import NoSocketsTestCase

# AA Forum
from aa_forum.helper.eve_images import get_character_portrait_from_evecharacter
from aa_forum.tests.fixtures.randomise import random_id


class TestHelperEveImages(NoSocketsTestCase):
    """
    Testing the EVE image helpers
    """

    def setUp(self) -> None:
        self.user_1001 = AuthUtils.create_member(username="Jean-Luc_Picard")
        AuthUtils.add_main_character_2(
            user=self.user_1001,
            name="Jean-Luc Picard",
            character_id=random_id(),
            corp_id=2001,
            corp_name="Starfleet Command",
            corp_ticker="SFC",
            alliance_id=3001,
            alliance_name="United Federation of Planets",
            disconnect_signals=True,
        )
        self.user_1001 = AuthUtils.add_permissions_to_user(
            perms=[
                AuthUtils.get_permission_by_name(perm="aa_forum.basic_access"),
            ],
            user=self.user_1001,
        )

    def test_should_return_character_portrait_url(self):
        """
        Test should return character portrait URL

        :return:
        :rtype:
        """

        character = self.user_1001.profile.main_character

        portrait_url = get_character_portrait_from_evecharacter(character=character)
        expected_url = f"https://images.evetech.net/characters/{character.character_id}/portrait?size=32"  # pylint: disable=line-too-long

        self.assertEqual(first=portrait_url, second=expected_url)

    def test_should_return_character_portrait_html(self):
        """
        Test should return character portrait HTML

        :return:
        :rtype:
        """

        character = self.user_1001.profile.main_character

        portrait_html = get_character_portrait_from_evecharacter(
            character=character, as_html=True
        )
        expected_url = f"https://images.evetech.net/characters/{character.character_id}/portrait?size=32"  # pylint: disable=line-too-long
        expected_html = (
            '<img class="aa-forum-character-portrait img rounded" '
            f'src="{expected_url}" alt="{character.character_name}" '
            'width="32" height="32" loading="lazy">'
        )

        self.assertEqual(first=portrait_html, second=expected_html)
