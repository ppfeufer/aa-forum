"""
EVE-related test fixtures.
"""

# Alliance Auth
from allianceauth.eveonline.models import EveCharacter


def create_eve_character(
    character_id: int, character_name: str, **kwargs
) -> EveCharacter:
    """
    Create an EveCharacter instance for testing purposes.

    :param character_id: The ID of the Eve character.
    :param character_name: The name of the Eve character.
    :param kwargs: Additional keyword arguments to override default character attributes.
    :return: An instance of EveCharacter.
    """

    params = {
        "character_id": character_id,
        "character_name": character_name,
        "corporation_id": 2001,
        "corporation_name": "Starfleet Command",
        "corporation_ticker": "SFC",
        "alliance_id": 3001,
        "alliance_name": "United Federation of Planets",
        "alliance_ticker": "UFP",
    }
    params.update(kwargs)

    return EveCharacter.objects.create(**params)
