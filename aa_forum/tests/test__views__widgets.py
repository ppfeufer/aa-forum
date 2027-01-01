"""
Tests for the widgets views
"""

# Standard Library
from http import HTTPStatus

# Django
from django.test import RequestFactory
from django.urls import reverse

# Alliance Auth
from allianceauth.tests.auth_utils import AuthUtils
from allianceauth.utils.testing import NoSocketsTestCase

# AA Forum
from aa_forum.helper.user import get_user_profile
from aa_forum.models import LastMessageSeen
from aa_forum.tests.fixtures.messages import create_fake_messages
from aa_forum.tests.fixtures.models import create_board, create_category, create_topic
from aa_forum.tests.fixtures.randomise import random_id
from aa_forum.views.widgets import dashboard_widgets


class TestDashboardWidgets(NoSocketsTestCase):
    """
    Tests for dashboard_widgets
    """

    def test_returns_empty_string_when_user_has_no_basic_access(self):
        """
        Test that the dashboard_widgets function returns empty string when user has no basic access

        :return:
        :rtype:
        """

        user = AuthUtils.create_member(username="William_Riker")
        AuthUtils.add_main_character_2(
            user=user,
            name="William Riker",
            character_id=random_id(),
            corp_id=2001,
            corp_name="Starfleet Command",
            corp_ticker="SFC",
            alliance_id=3001,
            alliance_name="United Federation of Planets",
            disconnect_signals=True,
        )

        request = RequestFactory().get("/")
        request.user = user

        result = dashboard_widgets(request)

        self.assertEqual(first=result, second="")

    def test_renders_dashboard_markup_when_user_has_basic_access(self):
        """
        Test that the dashboard_widgets function returns dashboard markup when user has basic access

        :return:
        :rtype:
        """

        user = AuthUtils.create_member(username="William_Riker")
        AuthUtils.add_main_character_2(
            user=user,
            name="William Riker",
            character_id=random_id(),
            corp_id=2001,
            corp_name="Starfleet Command",
            corp_ticker="SFC",
            alliance_id=3001,
            alliance_name="United Federation of Planets",
            disconnect_signals=True,
        )
        user = AuthUtils.add_permissions_to_user(
            perms=[
                AuthUtils.get_permission_by_name(perm="aa_forum.basic_access"),
            ],
            user=user,
        )

        # ensure the user profile exists and toggle the unread topics widget on
        profile = get_user_profile(user=user)
        profile.show_unread_topics_dashboard_widget = True
        profile.save()

        request = RequestFactory().get("/")
        request.user = user

        result = dashboard_widgets(request)

        # outer container should always be present for permitted users
        self.assertIn('id="aa-forum-dashboard-widgets"', result)

        # when the profile flag is enabled the unread-topics widget container should be rendered
        self.assertIn('id="aa-forum-dashboard-widget-unread-topics"', result)


class TestAjaxUnreadTopics(NoSocketsTestCase):
    """
    Tests for ajax_unread_topics
    """

    def test_returns_204_when_user_profile_flag_disabled_even_if_unread_exist(self):
        """
        Test returns HTTP204 when user profile flag is disabled even if unread exists

        :return:
        :rtype:
        """

        user = AuthUtils.create_member(username="William_Riker")
        AuthUtils.add_main_character_2(
            user=user,
            name="William Riker",
            character_id=random_id(),
            corp_id=2001,
            corp_name="Starfleet Command",
            corp_ticker="SFC",
            alliance_id=3001,
            alliance_name="United Federation of Planets",
            disconnect_signals=True,
        )
        user = AuthUtils.add_permissions_to_user(
            perms=[
                AuthUtils.get_permission_by_name(perm="aa_forum.basic_access"),
            ],
            user=user,
        )
        category = create_category(name="Science")
        board = create_board(name="Physics", category=category)
        topic = create_topic(subject="Mysteries", board=board)
        create_fake_messages(topic=topic, amount=3)

        # Ensure profile flag remains False (default)
        self.client.force_login(user=user)
        response = self.client.get(
            path=reverse(viewname="aa_forum:widgets_ajax_unread_topics")
        )

        self.assertEqual(first=response.status_code, second=HTTPStatus.NO_CONTENT)

    def test_returns_204_when_no_unread_boards_even_if_widget_enabled(self):
        """
        Test returns HTTP204 when no unread boards exist even if the widget is enabled

        :return:
        :rtype:
        """

        user = AuthUtils.create_member(username="Data")
        AuthUtils.add_main_character_2(
            user=user,
            name="Data",
            character_id=random_id(),
            corp_id=2001,
            corp_name="Starfleet Command",
            corp_ticker="SFC",
            alliance_id=3001,
            alliance_name="United Federation of Planets",
            disconnect_signals=True,
        )
        user = AuthUtils.add_permissions_to_user(
            perms=[
                AuthUtils.get_permission_by_name(perm="aa_forum.basic_access"),
            ],
            user=user,
        )

        category = create_category(name="Math")
        board = create_board(name="Algebra", category=category)
        topic = create_topic(subject="Problems", board=board)
        create_fake_messages(topic=topic, amount=2)

        # Mark topic as seen by the user
        LastMessageSeen.objects.create(
            topic=topic,
            user=user,
            message_time=topic.messages.order_by("-time_posted")[0].time_posted,
        )

        profile = get_user_profile(user=user)
        profile.show_unread_topics_dashboard_widget = True
        profile.save()

        self.client.force_login(user=user)
        response = self.client.get(
            path=reverse(viewname="aa_forum:widgets_ajax_unread_topics")
        )

        self.assertEqual(first=response.status_code, second=HTTPStatus.NO_CONTENT)

    def test_renders_unread_topics_fragment_when_unread_exist_and_widget_enabled(self):
        """
        Test renders unread topics fragment when unread exist and widget enabled

        :return:
        :rtype:
        """

        user = AuthUtils.create_member(username="Benjamin_Sisko")
        AuthUtils.add_main_character_2(
            user=user,
            name="Benjamin Sisko",
            character_id=random_id(),
            corp_id=2001,
            corp_name="Starfleet Command",
            corp_ticker="SFC",
            alliance_id=3001,
            alliance_name="United Federation of Planets",
            disconnect_signals=True,
        )
        user = AuthUtils.add_permissions_to_user(
            perms=[
                AuthUtils.get_permission_by_name(perm="aa_forum.basic_access"),
            ],
            user=user,
        )

        category = create_category(name="History")
        board = create_board(name="Ancients", category=category)
        topic = create_topic(subject="Legends", board=board)
        create_fake_messages(topic=topic, amount=4)

        profile = get_user_profile(user=user)
        profile.show_unread_topics_dashboard_widget = True
        profile.save()

        self.client.force_login(user=user)
        response = self.client.get(
            path=reverse(viewname="aa_forum:widgets_ajax_unread_topics")
        )

        self.assertEqual(first=response.status_code, second=HTTPStatus.OK)
        self.assertContains(response=response, text=board.name)
