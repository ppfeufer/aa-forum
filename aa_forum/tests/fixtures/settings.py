"""
Settings test helpers.
"""

# AA Forum
from aa_forum.models import Setting


def my_get_setting(setting_key: str) -> str:
    """
    Retrieve the value of a setting based on its key.

    :param setting_key: The key of the setting to retrieve.
    :return: The value of the setting.
    """

    if setting_key == Setting.Field.MESSAGESPERPAGE:
        return "5"

    return Setting.objects.get_setting(setting_key=setting_key)
