"""
Test for the helpers
"""

# Alliance Auth
from allianceauth.groupmanagement.models import Group
from allianceauth.tests.auth_utils import AuthUtils
from allianceauth.utils.testing import NoSocketsTestCase

# AA Forum
from aa_forum.helper.user import get_main_character_from_user
from aa_forum.models import get_sentinel_user
from aa_forum.tests.fixtures.eve import create_eve_character
from aa_forum.tests.fixtures.randomise import random_id


class TestGetMainCharacterFromUser(NoSocketsTestCase):
    """
    Test get_main_character_from_user
    """

    def setUp(self) -> None:
        """
        Set up groups and users

        :return:
        :rtype:
        """

        super().setUp()
        self.group = Group.objects.create(name="Enterprise Crew")

        self.user_main_character = AuthUtils.create_member(username="William T. Riker")
        AuthUtils.add_main_character_2(
            user=self.user_main_character,
            name="William T. Riker",
            character_id=random_id(),
            corp_id=2001,
            corp_name="Starfleet Command",
            corp_ticker="SFC",
            alliance_id=3001,
            alliance_name="United Federation of Planets",
            disconnect_signals=True,
        )

        self.character_without_profile = create_eve_character(
            character_id=random_id(), character_name="Christopher Pike"
        )

    def test_get_main_character_from_user_should_return_character_name(self):
        """
        Test should return the main character name for a user with a character

        :return:
        :rtype:
        """

        character_name = get_main_character_from_user(self.user_main_character)

        self.assertEqual(first=character_name, second="William T. Riker")

    def test_get_main_character_from_user_should_return_user_name(self):
        """
        Test should return the username for a user without a character

        :return:
        :rtype:
        """

        user = AuthUtils.create_member(username="William Riker")

        character_name = get_main_character_from_user(user=user)

        self.assertEqual(first=character_name, second="William Riker")

    def test_get_main_character_from_user_should_return_sentinel_user(self):
        """
        Test should return "deleted" (Sentinel User) if user has no profile

        :return:
        :rtype:
        """

        user = get_sentinel_user()

        character_name = get_main_character_from_user(user=user)

        self.assertEqual(first=character_name, second="deleted")

    def test_get_main_character_from_user_should_return_sentinel_user_for_none(self):
        """
        Test should return "deleted" (Sentinel User) if user is None

        :return:
        :rtype:
        """

        user = None

        character_name = get_main_character_from_user(user=user)

        self.assertEqual(first=character_name, second="deleted")
