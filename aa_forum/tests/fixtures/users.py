"""
User test fixtures.
"""

# Alliance Auth
from allianceauth.authentication.models import User
from allianceauth.tests.auth_utils import AuthUtils


def get_or_create_test_user(character_id: int, character_name: str) -> User:
    """
    Retrieve or create a test user with the given character ID and name.

    :param character_id: The ID of the character.
    :param character_name: The name of the character.
    :return: An instance of User corresponding to the character.
    """

    username = character_name.replace("'", "").replace(" ", "_")

    try:
        return User.objects.get(username=username)
    except User.DoesNotExist:
        user = AuthUtils.create_member(username=username)
        AuthUtils.add_main_character_2(
            user=user,
            name=character_name,
            character_id=character_id,
            corp_id=2001,
            corp_name="Starfleet Command",
            corp_ticker="SFC",
            alliance_id=3001,
            alliance_name="United Federation of Planets",
            disconnect_signals=True,
        )

        return user
