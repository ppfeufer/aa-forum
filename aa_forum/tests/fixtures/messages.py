"""
Message test fixtures.
"""

# Standard Library
import datetime as dt
import random
from unittest.mock import patch

# Third Party
from faker import Faker

# Django
from django.utils.timezone import now

# Alliance Auth
from allianceauth.authentication.models import User

# AA Forum
from aa_forum.models import Message, Topic

fake = Faker()

MESSAGE_DATETIME_HOURS_INTO_PAST = 240
MESSAGE_DATETIME_MINUTES_OFFSET = 2
NEW_MESSAGE_DATETIME = now() - dt.timedelta(hours=MESSAGE_DATETIME_HOURS_INTO_PAST)


def create_fake_message(topic: Topic, user: User) -> Message:
    """
    Create a fake message for testing purposes.

    :param topic: The topic to which the message belongs.
    :param user: The user who created the message.
    :return: An instance of Message.
    """

    return Message.objects.create(
        topic=topic,
        message=f"<p>{fake.sentence()}</p>",
        user_created=user,
    )


def create_fake_messages(topic: Topic, amount: int) -> list[Message]:
    """
    Create multiple fake messages for testing purposes.

    :param topic: The topic to which the messages belong.
    :param amount: The number of messages to create.
    :return: A list of Message instances.
    """

    users = list(User.objects.all())
    messages = []

    with patch("django.utils.timezone.now", new=message_datetime):
        for _ in range(amount):
            messages.append(create_fake_message(topic=topic, user=random.choice(users)))

    return messages


def message_datetime() -> dt.datetime:
    """
    Generate the datetime for a new message, incrementing the minutes offset.

    :return: The datetime for the new message.
    """

    global MESSAGE_DATETIME_MINUTES_OFFSET

    new_message_datetime = NEW_MESSAGE_DATETIME + dt.timedelta(
        minutes=MESSAGE_DATETIME_MINUTES_OFFSET
    )

    MESSAGE_DATETIME_MINUTES_OFFSET += 2

    return new_message_datetime
