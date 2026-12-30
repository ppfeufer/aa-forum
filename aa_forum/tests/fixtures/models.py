"""
Django model test factories.
"""

# Third Party
from faker import Faker

# AA Forum
from aa_forum.models import (
    Board,
    Category,
    LastMessageSeen,
    Message,
    PersonalMessage,
    Setting,
    Topic,
)
from aa_forum.tests.fixtures.randomise import random_id
from aa_forum.tests.fixtures.users import get_or_create_test_user

fake = Faker()


def create_category(**kwargs) -> Category:
    """
    Create a Category instance for testing purposes.

    :param kwargs: Additional keyword arguments to override default category attributes.
    :return: An instance of Category.
    """

    kwargs.setdefault("name", fake.name())

    return Category.objects.create(**kwargs)


def create_board(**kwargs) -> Board:
    """
    Create a Board instance for testing purposes.

    :param kwargs: Additional keyword arguments to override default board attributes.
    :return: An instance of Board.
    """

    kwargs.setdefault("name", fake.name())
    kwargs.setdefault("category", create_category())

    return Board.objects.create(**kwargs)


def create_topic(**kwargs) -> Topic:
    """
    Create a Topic instance for testing purposes.

    :param kwargs: Additional keyword arguments to override default topic attributes.
    :return: An instance of Topic.
    """

    kwargs.setdefault("subject", fake.name())
    kwargs.setdefault("board", create_board())

    return Topic.objects.create(**kwargs)


def create_message(**kwargs) -> Message:
    """
    Create a Message instance for testing purposes.

    :param kwargs: Additional keyword arguments to override default message attributes.
    :return: An instance of Message.
    """

    kwargs.setdefault("message", f"<p>{fake.sentence()}</p>")

    return Message.objects.create(**kwargs)


def create_last_message_seen(**kwargs) -> LastMessageSeen:
    """
    Create a LastMessageSeen instance for testing purposes.

    :param kwargs: Additional keyword arguments to override default attributes.
    :return: An instance of LastMessageSeen.
    """

    kwargs.setdefault(
        "user",
        get_or_create_test_user(
            character_id=random_id(),
            character_name="Jean-Luc Picard",
        ),
    )

    return LastMessageSeen.objects.create(**kwargs)


def create_personal_message(**kwargs) -> PersonalMessage:
    """
    Create a PersonalMessage instance for testing purposes.

    :param kwargs: Additional keyword arguments to override default personal message attributes.
    :return: An instance of PersonalMessage.
    """

    kwargs.setdefault(
        "sender",
        get_or_create_test_user(
            character_id=random_id(),
            character_name="Jean-Luc Picard",
        ),
    )
    kwargs.setdefault(
        "recipient",
        get_or_create_test_user(
            character_id=random_id(),
            character_name="Data",
        ),
    )
    kwargs.setdefault("subject", fake.sentence())

    return PersonalMessage.objects.create(**kwargs)


def create_setting(**kwargs) -> Setting:
    """
    Create a Setting instance for testing purposes.

    :param kwargs: Additional keyword arguments to override default setting attributes.
    :return: An instance of Setting.
    """

    return Setting.objects.create(**kwargs)
