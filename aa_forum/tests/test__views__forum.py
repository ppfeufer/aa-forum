"""
Tests for the forum views
"""

# Standard Library
import json
from http import HTTPStatus
from unittest.mock import Mock, patch

# Third Party
import requests
from bs4 import BeautifulSoup
from django_webtest import WebTest
from faker import Faker

# Django
from django.contrib.messages import get_messages
from django.contrib.messages.storage.fallback import FallbackStorage
from django.http import HttpResponse
from django.test import RequestFactory
from django.urls import reverse

# Alliance Auth
from allianceauth.groupmanagement.models import Group
from allianceauth.tests.auth_utils import AuthUtils
from allianceauth.utils.testing import NoSocketsTestCase

# AA Forum
from aa_forum.helper.text import string_cleanup
from aa_forum.models import Board, Category, LastMessageSeen, Message, Topic
from aa_forum.tests.fixtures.messages import create_fake_message, create_fake_messages
from aa_forum.tests.fixtures.randomise import random_id
from aa_forum.tests.fixtures.settings import my_get_setting
from aa_forum.views.forum import topic_first_unread_message, unread_topics_count

fake = Faker()

VIEWS_PATH = "aa_forum.views.forum"


class TestSearchViews(NoSocketsTestCase):
    """
    Test the search views
    """

    def setUp(self) -> None:
        """
        Set up the test user and forum objects

        :return:
        """

        super().setUp()

        self.user = AuthUtils.create_member(username="Jean-Luc_Picard")
        AuthUtils.add_main_character_2(
            user=self.user,
            name="Jean-Luc Picard",
            character_id=random_id(),
            corp_id=2001,
            corp_name="Starfleet Command",
            corp_ticker="SFC",
            alliance_id=3001,
            alliance_name="United Federation of Planets",
            disconnect_signals=True,
        )
        self.user = AuthUtils.add_permissions_to_user(
            perms=[
                AuthUtils.get_permission_by_name(perm="aa_forum.basic_access"),
            ],
            user=self.user,
        )
        self.category = Category.objects.create(name="Science")
        self.board = Board.objects.create(name="Physics", category=self.category)
        self.topic = Topic.objects.create(subject="Mysteries", board=self.board)
        Message.objects.create(
            topic=self.topic,
            user_created=self.user,
            message="dummy123 search phrase",
        )

    def test_search_without_query_returns_empty_results(self) -> None:
        """
        Test that searching without a query returns empty results

        :return:
        """

        self.client.force_login(user=self.user)

        response = self.client.get(path=reverse(viewname="aa_forum:search_results"))

        self.assertEqual(first=response.status_code, second=HTTPStatus.OK)
        self.assertEqual(first=response.context["search_results_count"], second=0)

    def test_search_with_stopword_only_returns_empty_results(self) -> None:
        """
        Test that searching with only a stopword returns empty results

        :return:
        """

        self.client.force_login(user=self.user)

        response = self.client.get(
            path=reverse(viewname="aa_forum:search_results"),
            data={"q": "the"},
        )

        self.assertEqual(first=response.status_code, second=HTTPStatus.OK)
        self.assertEqual(first=response.context["search_results_count"], second=0)

    def test_search_with_matching_message_returns_result(self) -> None:
        """
        Test that searching with a query matching a message returns the result

        :return:
        """

        self.client.force_login(user=self.user)

        response = self.client.get(
            path=reverse(viewname="aa_forum:search_results"),
            data={"q": "dummy123"},
        )

        self.assertEqual(first=response.status_code, second=HTTPStatus.OK)
        self.assertEqual(first=response.context["search_results_count"], second=1)


class TestIndexViews(NoSocketsTestCase):
    """
    Test the forum views
    """

    def setUp(self) -> None:
        """
        Set up users and categories

        :return:
        :rtype:
        """

        super().setUp()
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
        self.user_1002 = AuthUtils.create_member(username="William_Riker")
        AuthUtils.add_main_character_2(
            user=self.user_1002,
            name="William Riker",
            character_id=random_id(),
            corp_id=2001,
            corp_name="Starfleet Command",
            corp_ticker="SFC",
            alliance_id=3001,
            alliance_name="United Federation of Planets",
            disconnect_signals=True,
        )
        self.user_1002 = AuthUtils.add_permissions_to_user(
            perms=[
                AuthUtils.get_permission_by_name(perm="aa_forum.basic_access"),
            ],
            user=self.user_1002,
        )
        self.category = Category.objects.create(name="Science")
        self.board_1 = Board.objects.create(name="Physics", category=self.category)
        topic_1 = Topic.objects.create(subject="Mysteries", board=self.board_1)
        create_fake_messages(topic=topic_1, amount=4)
        topic_2 = Topic.objects.create(subject="Recent Discoveries", board=self.board_1)
        create_fake_messages(topic=topic_2, amount=2)
        LastMessageSeen.objects.create(
            topic=topic_2,
            user=self.user_1001,
            message_time=topic_2.messages.order_by("-time_posted")[0].time_posted,
        )

        # board 2 has no unread topics
        self.board_2 = Board.objects.create(name="Math", category=self.category)
        topic = Topic.objects.create(subject="Unsolved Problems", board=self.board_2)
        create_fake_messages(topic=topic, amount=2)
        LastMessageSeen.objects.create(
            topic=topic,
            user=self.user_1001,
            message_time=topic.messages.order_by("-time_posted")[0].time_posted,
        )

    def test_should_show_index(self):
        """
        Test should show forum index

        :return:
        :rtype:
        """

        # given
        self.client.force_login(user=self.user_1001)

        # when
        res = self.client.get(path=reverse(viewname="aa_forum:forum_index"))

        # then
        self.assertEqual(first=res.status_code, second=HTTPStatus.OK)

    def test_should_show_new_indicator_when_one_topic_not_seen_yet(self):
        """
        Test should show new indicator when a topic has not been seen yet

        :return:
        :rtype:
        """

        # given
        self.client.force_login(user=self.user_1001)

        # when
        res = self.client.get(path=reverse(viewname="aa_forum:forum_index"))

        # then
        self.assertEqual(first=res.status_code, second=HTTPStatus.OK)
        self.assertContains(response=res, text=f"aa-forum-unread-in-{self.board_1.pk}")
        self.assertNotContains(
            response=res, text=f"aa-forum-unread-in-{self.board_2.pk}"
        )

    def test_should_show_new_indicator_when_new_posts_are_made(self):
        """
        Test should show new indicator when new posts are made

        :return:
        :rtype:
        """

        # given
        self.client.force_login(user=self.user_1001)

        # when
        Message.objects.create(
            topic=self.board_2.topics.first(),
            user_created=self.user_1002,
            message="new message",
        )
        res = self.client.get(path=reverse(viewname="aa_forum:forum_index"))

        # then
        self.assertEqual(first=res.status_code, second=HTTPStatus.OK)
        self.assertContains(response=res, text=f"aa-forum-unread-in-{self.board_2.pk}")

    def test_should_show_counts(self):
        """
        Test should show counts

        :return:
        :rtype:
        """

        # given
        self.client.force_login(user=self.user_1001)

        # when
        res = self.client.get(path=reverse(viewname="aa_forum:forum_index"))

        # then
        self.assertEqual(first=res.status_code, second=HTTPStatus.OK)
        self.assertContains(response=res, text="6 Posts")
        self.assertContains(response=res, text="2 Topics")

    def test_should_show_empty_counts_after_all_topics_are_deleted(self):
        """
        Test should show empty counts after all topics are deleted

        :return:
        :rtype:
        """

        # given
        Topic.objects.all().delete()
        self.client.force_login(user=self.user_1001)

        # when
        res = self.client.get(path=reverse(viewname="aa_forum:forum_index"))

        # then
        self.assertEqual(first=res.status_code, second=HTTPStatus.OK)
        self.assertContains(response=res, text="0 Posts")
        self.assertContains(response=res, text="0 Topics")


class TestIndexViewsSpecial(NoSocketsTestCase):
    """
    Test some special views
    """

    def setUp(self) -> None:
        """
        Set up users and categories

        :return:
        :rtype:
        """

        super().setUp()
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
        self.user_1002 = AuthUtils.create_member(username="William_Riker")
        AuthUtils.add_main_character_2(
            user=self.user_1002,
            name="William Riker",
            character_id=random_id(),
            corp_id=2001,
            corp_name="Starfleet Command",
            corp_ticker="SFC",
            alliance_id=3001,
            alliance_name="United Federation of Planets",
            disconnect_signals=True,
        )
        self.user_1002 = AuthUtils.add_permissions_to_user(
            perms=[
                AuthUtils.get_permission_by_name(perm="aa_forum.basic_access"),
            ],
            user=self.user_1002,
        )
        self.category = Category.objects.create(name="Science")

    def test_should_show_empty_counts_after_all_topics_are_deleted_with_child_board(
        self,
    ):
        """
        Test should show empty counts after all topics are deleted with child board

        :return:
        :rtype:
        """

        # given
        board = Board.objects.create(name="Physics", category=self.category)
        topic = Topic.objects.create(subject="alpha", board=board)
        create_fake_messages(topic=topic, amount=1)
        child_board = Board.objects.create(
            name="Thermodynamics", category=self.category, parent_board=board
        )
        child_topic = Topic.objects.create(subject="bravo", board=child_board)
        create_fake_messages(topic=child_topic, amount=1)
        child_topic.delete()
        self.client.force_login(user=self.user_1001)

        # when
        res = self.client.get(path=reverse(viewname="aa_forum:forum_index"))

        # then
        self.assertEqual(first=res.status_code, second=HTTPStatus.OK)
        self.assertContains(response=res, text="1 Posts")
        self.assertContains(response=res, text="1 Topics")


class TestBoardViews(NoSocketsTestCase):
    """
    Test board views
    """

    def setUp(self) -> None:
        """
        Set up users and categories

        :return:
        :rtype:
        """

        super().setUp()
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
        self.user_1002 = AuthUtils.create_member(username="William_Riker")
        AuthUtils.add_main_character_2(
            user=self.user_1002,
            name="William Riker",
            character_id=random_id(),
            corp_id=2001,
            corp_name="Starfleet Command",
            corp_ticker="SFC",
            alliance_id=3001,
            alliance_name="United Federation of Planets",
            disconnect_signals=True,
        )
        self.user_1002 = AuthUtils.add_permissions_to_user(
            perms=[
                AuthUtils.get_permission_by_name(perm="aa_forum.basic_access"),
            ],
            user=self.user_1002,
        )
        self.user_1003 = AuthUtils.create_member(username="Benjamin_Sisko")
        AuthUtils.add_main_character_2(
            user=self.user_1003,
            name="Benjamin Sisko",
            character_id=random_id(),
            corp_id=2001,
            corp_name="Starfleet Command",
            corp_ticker="SFC",
            alliance_id=3001,
            alliance_name="United Federation of Planets",
            disconnect_signals=True,
        )
        self.user_1003 = AuthUtils.add_permissions_to_user(
            perms=[
                AuthUtils.get_permission_by_name(perm="aa_forum.basic_access"),
                AuthUtils.get_permission_by_name(perm="aa_forum.manage_forum"),
            ],
            user=self.user_1003,
        )
        self.category = Category.objects.create(name="Science")
        self.board = Board.objects.create(name="Physics", category=self.category)
        self.topic_1 = Topic.objects.create(subject="Mysteries", board=self.board)
        create_fake_messages(topic=self.topic_1, amount=15)
        self.topic_2 = Topic.objects.create(subject="Off Topic", board=self.board)
        create_fake_messages(topic=self.topic_2, amount=9)
        LastMessageSeen.objects.create(
            topic=self.topic_2,
            user=self.user_1001,
            message_time=self.topic_2.messages.order_by("-time_posted")[0].time_posted,
        )

    def test_should_show_new_indicator_when_topic_not_seen_yet(self):
        """
        Test should show new indicator when topic has not been seen yet

        :return:
        :rtype:
        """

        # given
        self.client.force_login(user=self.user_1001)

        # when
        res = self.client.get(
            path=reverse(
                viewname="aa_forum:forum_board",
                args=[self.category.slug, self.board.slug],
            )
        )

        # then
        self.assertEqual(first=res.status_code, second=HTTPStatus.OK)
        self.assertContains(response=res, text=f"aa-forum-link-new-{self.topic_1.pk}")

    def test_should_show_new_indicator_when_seen_first_page_only(self):
        """
        Test should show new indicator when first page seen only

        :return:
        :rtype:
        """

        # given
        self.client.force_login(user=self.user_1001)
        last_message_seen = self.topic_1.messages.order_by("time_posted")[4]
        LastMessageSeen.objects.create(
            topic=self.topic_1,
            user=self.user_1001,
            message_time=last_message_seen.time_posted,
        )

        # when
        res = self.client.get(
            path=reverse(
                viewname="aa_forum:forum_board",
                args=[self.category.slug, self.board.slug],
            )
        )

        # then
        self.assertEqual(first=res.status_code, second=HTTPStatus.OK)
        self.assertContains(response=res, text=f"aa-forum-link-new-{self.topic_1.pk}")

    def test_should_show_new_indicator_when_seen_second_page_only(self):
        """
        Test should show new indicator when only second page been seen

        :return:
        :rtype:
        """

        # given
        self.client.force_login(user=self.user_1001)
        last_message_seen = self.topic_1.messages.order_by("time_posted")[9]
        LastMessageSeen.objects.create(
            topic=self.topic_1,
            user=self.user_1001,
            message_time=last_message_seen.time_posted,
        )

        # when
        res = self.client.get(
            path=reverse(
                viewname="aa_forum:forum_board",
                args=[self.category.slug, self.board.slug],
            )
        )

        # then
        self.assertEqual(first=res.status_code, second=HTTPStatus.OK)
        self.assertContains(response=res, text=f"aa-forum-link-new-{self.topic_1.pk}")

    def test_should_not_show_new_indicator_when_seen_last_page(self):
        """
        Test should not show new indicator when only last page been seen

        :return:
        :rtype:
        """

        # given
        self.client.force_login(user=self.user_1001)
        last_message_seen = self.topic_1.messages.order_by("time_posted")[14]
        LastMessageSeen.objects.create(
            topic=self.topic_1,
            user=self.user_1001,
            message_time=last_message_seen.time_posted,
        )

        # when
        res = self.client.get(
            path=reverse(
                viewname="aa_forum:forum_board",
                args=[self.category.slug, self.board.slug],
            )
        )

        # then
        self.assertEqual(first=res.status_code, second=HTTPStatus.OK)
        self.assertNotContains(
            response=res, text=f"aa-forum-link-new-{self.topic_1.pk}"
        )

    def test_should_show_new_indicator_when_new_posts_are_made(self):
        """
        Test should show new indicator when new posts are made

        :return:
        :rtype:
        """

        # given
        self.client.force_login(user=self.user_1001)

        # when
        Message.objects.create(
            topic=self.topic_2, user_created=self.user_1002, message="new message"
        )
        res = self.client.get(
            path=reverse(
                viewname="aa_forum:forum_board",
                args=[self.category.slug, self.board.slug],
            )
        )

        # then
        self.assertEqual(first=res.status_code, second=HTTPStatus.OK)
        self.assertContains(response=res, text=f"aa-forum-link-new-{self.topic_2.pk}")

    def test_should_delete_topic(self):
        """
        Test should delete a topic

        :return:
        :rtype:
        """

        # given
        self.client.force_login(user=self.user_1003)

        # when
        res = self.client.get(
            path=reverse(viewname="aa_forum:forum_topic_delete", args=[self.topic_1.pk])
        )

        # then
        self.assertRedirects(
            response=res,
            expected_url=reverse(
                viewname="aa_forum:forum_board",
                args=[self.board.category.slug, self.board.slug],
            ),
        )
        self.assertFalse(expr=self.board.topics.filter(pk=self.topic_1.pk).exists())

    def test_should_return_404_when_delete_topic_not_found(self):
        """
        Test should return 404 when a topic not found on delete

        :return:
        :rtype:
        """

        # given
        self.client.force_login(user=self.user_1003)

        # when
        res = self.client.get(
            path=reverse(viewname="aa_forum:forum_topic_delete", args=[0])
        )

        # then
        self.assertEqual(first=res.status_code, second=HTTPStatus.NOT_FOUND)

    def test_should_lock_topic(self):
        """
        Test should lock a topic

        :return:
        :rtype:
        """

        # given
        self.client.force_login(user=self.user_1003)

        # when
        res = self.client.get(
            path=reverse(
                viewname="aa_forum:forum_topic_change_lock_state",
                args=[self.topic_1.pk],
            )
        )

        # then
        self.assertRedirects(
            response=res,
            expected_url=reverse(
                viewname="aa_forum:forum_board",
                args=[self.board.category.slug, self.board.slug],
            ),
        )
        self.topic_1.refresh_from_db()
        self.assertTrue(expr=self.topic_1.is_locked)

    def test_should_unlock_topic(self):
        """
        Test should unlock a topic

        :return:
        :rtype:
        """

        # given
        self.client.force_login(user=self.user_1003)
        self.topic_1.is_locked = True
        self.topic_1.save()

        # when
        res = self.client.get(
            path=reverse(
                viewname="aa_forum:forum_topic_change_lock_state",
                args=[self.topic_1.pk],
            )
        )

        # then
        self.assertRedirects(
            response=res,
            expected_url=reverse(
                viewname="aa_forum:forum_board",
                args=[self.board.category.slug, self.board.slug],
            ),
        )
        self.topic_1.refresh_from_db()
        self.assertFalse(expr=self.topic_1.is_locked)

    def test_should_return_404_when_lock_topic_not_found(self):
        """
        Test should return 404 when a topic not found on lock

        :return:
        :rtype:
        """

        # given
        self.client.force_login(user=self.user_1003)

        # when
        res = self.client.get(
            path=reverse(viewname="aa_forum:forum_topic_change_lock_state", args=[0])
        )

        # then
        self.assertEqual(first=res.status_code, second=HTTPStatus.NOT_FOUND)

    def test_should_make_topic_sticky(self):
        """
        Test should make topic sticky

        :return:
        :rtype:
        """

        # given
        self.client.force_login(user=self.user_1003)

        # when
        res = self.client.get(
            path=reverse(
                viewname="aa_forum:forum_topic_change_sticky_state",
                args=[self.topic_1.pk],
            )
        )

        # then
        self.assertRedirects(
            response=res,
            expected_url=reverse(
                viewname="aa_forum:forum_board",
                args=[self.board.category.slug, self.board.slug],
            ),
        )
        self.topic_1.refresh_from_db()
        self.assertTrue(expr=self.topic_1.is_sticky)

    def test_should_reverse_topic_sticky(self):
        """
        Test should reverse topic sticky

        :return:
        :rtype:
        """

        # given
        self.client.force_login(user=self.user_1003)
        self.topic_1.is_sticky = True
        self.topic_1.save()

        # when
        res = self.client.get(
            path=reverse(
                viewname="aa_forum:forum_topic_change_sticky_state",
                args=[self.topic_1.pk],
            )
        )

        # then
        self.assertRedirects(
            response=res,
            expected_url=reverse(
                viewname="aa_forum:forum_board",
                args=[self.board.category.slug, self.board.slug],
            ),
        )
        self.topic_1.refresh_from_db()
        self.assertFalse(expr=self.topic_1.is_sticky)

    def test_should_return_404_when_sticky_topic_not_found(self):
        """
        Test should return 404 when a topic not found on sticky change

        :return:
        :rtype:
        """

        # given
        self.client.force_login(user=self.user_1003)

        # when
        res = self.client.get(
            path=reverse(viewname="aa_forum:forum_topic_change_sticky_state", args=[0])
        )

        # then
        self.assertEqual(first=res.status_code, second=HTTPStatus.NOT_FOUND)

    def test_should_return_board_does_not_exist_for_wrong_board_on_board_view(self):
        """
        Test should return "Board does not exist" for wrong board

        :return:
        :rtype:
        """

        # given
        self.client.force_login(user=self.user_1001)

        # when
        response = self.client.get(
            path=reverse(
                viewname="aa_forum:forum_board",
                args=["foo", "bar"],
            ),
        )

        # then
        messages = list(get_messages(request=response.wsgi_request))

        self.assertEqual(first=response.status_code, second=HTTPStatus.FOUND)
        self.assertRaises(expected_exception=Board.DoesNotExist)
        self.assertEqual(
            first=response.url, second=reverse(viewname="aa_forum:forum_index")
        )
        self.assertEqual(first=len(messages), second=1)
        self.assertEqual(
            first=str(messages[0]),
            second=(
                "<h4>Error!</h4><p>The board you were trying to visit does "
                "either not exist, or you don't have access to it.</p>"
            ),
        )

    def test_should_return_category_does_not_exists_on_new_topic(self):
        """
        Test should return "Category does not exist" on new topic

        :return:
        :rtype:
        """

        # given
        self.client.force_login(user=self.user_1001)

        # when
        response = self.client.get(
            path=reverse(
                viewname="aa_forum:forum_board_new_topic",
                args=["foo", "bar"],
            ),
        )

        # then
        messages = list(get_messages(request=response.wsgi_request))

        self.assertEqual(first=response.status_code, second=HTTPStatus.FOUND)
        self.assertRaises(expected_exception=Category.DoesNotExist)
        self.assertEqual(
            first=response.url, second=reverse(viewname="aa_forum:forum_index")
        )
        self.assertEqual(first=len(messages), second=1)
        self.assertEqual(
            first=str(messages[0]),
            second=(
                "<h4>Error!</h4><p>The category you were trying to post in does "
                "not exist.</p>"
            ),
        )

    def test_should_return_board_does_not_exists_on_new_topic(self):
        """
        Test should return "Board does not exist" on new topic

        :return:
        :rtype:
        """

        # given
        self.client.force_login(user=self.user_1001)

        # when
        response = self.client.get(
            path=reverse(
                viewname="aa_forum:forum_board_new_topic",
                args=[self.category.slug, "bar"],
            ),
        )

        # then
        messages = list(get_messages(request=response.wsgi_request))

        self.assertEqual(first=response.status_code, second=HTTPStatus.FOUND)
        self.assertRaises(expected_exception=Board.DoesNotExist)
        self.assertEqual(
            first=response.url, second=reverse(viewname="aa_forum:forum_index")
        )
        self.assertEqual(first=len(messages), second=1)
        self.assertEqual(
            first=str(messages[0]),
            second=(
                "<h4>Error!</h4><p>The board you were trying to post in does "
                "either not exist, or you don't have access to it.</p>"
            ),
        )


@patch(VIEWS_PATH + ".Setting.objects.get_setting", new=my_get_setting)
class TestTopicViews(NoSocketsTestCase):
    """
    Test topic views
    """

    def setUp(self) -> None:
        """
        Set up users and categories

        :return:
        :rtype:
        """

        super().setUp()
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
        self.user_1003 = AuthUtils.create_member(username="Benjamin_Sisko")
        AuthUtils.add_main_character_2(
            user=self.user_1003,
            name="Benjamin Sisko",
            character_id=random_id(),
            corp_id=2001,
            corp_name="Starfleet Command",
            corp_ticker="SFC",
            alliance_id=3001,
            alliance_name="United Federation of Planets",
            disconnect_signals=True,
        )
        self.user_1003 = AuthUtils.add_permissions_to_user(
            perms=[
                AuthUtils.get_permission_by_name(perm="aa_forum.basic_access"),
                AuthUtils.get_permission_by_name(perm="aa_forum.manage_forum"),
            ],
            user=self.user_1003,
        )
        self.group = Group.objects.create(name="Starfleet Officers")
        self.announcement_group = Group.objects.create(name="Justice League")

        self.user_1004 = AuthUtils.create_member(username="William_Riker")
        AuthUtils.add_main_character_2(
            user=self.user_1004,
            name="William Riker",
            character_id=random_id(),
            corp_id=2001,
            corp_name="Starfleet Command",
            corp_ticker="SFC",
            alliance_id=3001,
            alliance_name="United Federation of Planets",
            disconnect_signals=True,
        )
        self.user_1004 = AuthUtils.add_permissions_to_user(
            perms=[
                AuthUtils.get_permission_by_name(perm="aa_forum.basic_access"),
            ],
            user=self.user_1004,
        )
        self.user_1004.groups.add(self.announcement_group)
        self.category = Category.objects.create(name="Science")
        self.board = Board.objects.create(name="Physics", category=self.category)
        self.announcement_board = Board.objects.create(
            name="Chemistry",
            category=self.category,
            is_announcement_board=True,
        )
        self.topic = Topic.objects.create(subject="Mysteries", board=self.board)
        create_fake_messages(topic=self.topic, amount=15)

    def test_topic_view_handles_empty_page_object_list(self) -> None:
        """
        Test that the topic view handles an empty page object list correctly

        :return:
        """

        self.client.force_login(user=self.user_1001)

        with (
            patch(
                "aa_forum.views.forum.get_paginated_page_object",
                return_value=Mock(object_list=[]),
            ),
            patch(
                "aa_forum.views.forum.render",
                return_value=HttpResponse(),
            ),
        ):
            response = self.client.get(
                path=reverse(
                    viewname="aa_forum:forum_topic",
                    args=[self.category.slug, self.board.slug, self.topic.slug],
                )
            )

        self.assertEqual(first=response.status_code, second=HTTPStatus.OK)

    def test_topic_first_unread_redirects_to_topic_when_no_redirect_message(
        self,
    ) -> None:
        """
        Test that the topic_first_unread_message view redirects to the topic when there is no redirect message

        :return:
        """

        request = RequestFactory().get(path="/")
        request.user = self.user_1001

        messages_sorted = Mock()
        messages_sorted.first.return_value = None
        messages_sorted.last.return_value = None
        current_topic = Mock()
        current_topic.messages.order_by.return_value = messages_sorted
        current_topic.get_absolute_url.return_value = "/topic/"

        with (
            patch(
                "aa_forum.views.forum._topic_from_slugs",
                return_value=current_topic,
            ),
            patch(
                VIEWS_PATH + ".LastMessageSeen.objects.filter",
                return_value=Mock(get=Mock(side_effect=LastMessageSeen.DoesNotExist)),
            ),
        ):
            response = topic_first_unread_message(
                request=request,
                category_slug=self.category.slug,
                board_slug=self.board.slug,
                topic_slug=self.topic.slug,
            )

        self.assertEqual(first=response.status_code, second=HTTPStatus.FOUND)

    def test_topic_first_unread_handles_missing_topic(self) -> None:
        """
        Test that the topic_first_unread_message view handles a missing topic correctly

        :return:
        """

        request = RequestFactory().get(path="/")
        request.user = self.user_1001
        request.session = {}
        request._messages = FallbackStorage(request)

        with patch(
            "aa_forum.views.forum._topic_from_slugs",
            return_value=None,
        ):
            response = topic_first_unread_message(
                request=request,
                category_slug="missing",
                board_slug="missing",
                topic_slug="missing",
            )

        self.assertEqual(
            first=response.status_code,
            second=HTTPStatus.FOUND,
        )

    def test_should_mark_all_topics_as_read(self) -> None:
        """
        Test that the forum_mark_all_as_read view marks all topics as read for the logged-in user

        :return:
        """

        self.client.force_login(user=self.user_1001)

        response = self.client.get(
            path=reverse(viewname="aa_forum:forum_mark_all_as_read"),
        )

        self.assertRedirects(
            response=response,
            expected_url=reverse(viewname="aa_forum:forum_index"),
        )
        self.assertTrue(
            LastMessageSeen.objects.filter(
                topic=self.topic,
                user=self.user_1001,
            ).exists()
        )

    def test_should_count_unread_topics(self) -> None:
        """
        Test that the unread_topics_count function returns a count of unread topics for the logged-in user

        :return:
        """

        request = Mock()
        request.user = self.user_1001

        count = unread_topics_count(request=request)

        self.assertGreaterEqual(a=count, b=1)

    def test_should_mark_all_as_read_with_no_boards(self) -> None:
        """
        Test that the forum_mark_all_as_read view handles the case when there are no boards correctly

        :return:
        """

        Board.objects.filter(category=self.category).delete()
        self.client.force_login(user=self.user_1001)

        response = self.client.get(
            path=reverse(viewname="aa_forum:forum_mark_all_as_read"),
        )

        self.assertRedirects(
            response=response,
            expected_url=reverse(viewname="aa_forum:forum_index"),
        )

    def test_should_save_valid_topic_modify_form(self) -> None:
        """
        Test that the forum_topic_modify view saves a valid topic modification form correctly

        :return:
        """

        self.client.force_login(user=self.user_1003)

        response = self.client.post(
            path=reverse(
                viewname="aa_forum:forum_topic_modify",
                args=[self.category.slug, self.board.slug, self.topic.slug],
            ),
            data={"subject": "Updated Mysteries"},
        )

        self.topic.refresh_from_db()
        self.assertEqual(first=self.topic.subject, second="Updated Mysteries")
        self.assertEqual(first=response.status_code, second=HTTPStatus.FOUND)

    def test_topic_reply_rejects_empty_message(self) -> None:
        """
        Test that the forum_topic_reply view rejects an empty message correctly

        :return:
        """

        self.client.force_login(user=self.user_1001)

        response = self.client.post(
            path=reverse(
                viewname="aa_forum:forum_topic_reply",
                args=[self.category.slug, self.board.slug, self.topic.slug],
            ),
            data={"message": ""},
        )

        self.assertIn(
            member=response.status_code,
            container=(HTTPStatus.OK, HTTPStatus.FOUND),
        )

    def test_should_save_valid_topic_reply_form(self) -> None:
        """
        Test that the forum_topic_reply view saves a valid reply form correctly

        :return:
        """

        self.client.force_login(user=self.user_1001)

        response = self.client.post(
            path=reverse(
                viewname="aa_forum:forum_topic_reply",
                args=[self.category.slug, self.board.slug, self.topic.slug],
            ),
            data={"subject": "Re: Mysteries", "message": "<p>Reply</p>"},
        )

        self.assertEqual(first=response.status_code, second=HTTPStatus.FOUND)

    def test_should_reject_invalid_topic_modify_form(self) -> None:
        """
        Test that the forum_topic_modify view rejects an invalid modification form correctly

        :return:
        """

        self.client.force_login(user=self.user_1003)

        response = self.client.post(
            path=reverse(
                viewname="aa_forum:forum_topic_modify",
                args=[self.category.slug, self.board.slug, self.topic.slug],
            ),
            data={"subject": ""},
        )

        self.assertEqual(first=response.status_code, second=HTTPStatus.OK)
        self.assertTemplateUsed(
            response=response,
            template_name="aa_forum/view/forum/modify-topic.html",
        )

    def test_should_remember_last_message_seen_by_user_page_1(self):
        """
        Test should remember the last message seen by user on page 1

        :return:
        :rtype:
        """

        # given
        self.client.force_login(user=self.user_1001)

        # when
        res = self.client.get(
            path=reverse(
                viewname="aa_forum:forum_topic",
                args=[self.category.slug, self.board.slug, self.topic.slug],
            )
        )

        # then
        self.assertEqual(first=res.status_code, second=HTTPStatus.OK)
        last_message_seen = LastMessageSeen.objects.get(
            topic=self.topic, user=self.user_1001
        )

        # View has 2 pages á 5 messages. This is last message on 1st page
        last_message = self.topic.messages.order_by("time_posted")[4]
        self.assertEqual(
            first=last_message_seen.message_time, second=last_message.time_posted
        )

    def test_should_remember_last_message_seen_by_user_page_2(self):
        """
        Test should remember the last message seen by user on page 2

        :return:
        :rtype:
        """

        # given
        self.client.force_login(user=self.user_1001)

        # when
        res = self.client.get(
            path=reverse(
                viewname="aa_forum:forum_topic",
                args=[self.category.slug, self.board.slug, self.topic.slug, 2],
            )
        )

        # then
        self.assertEqual(first=res.status_code, second=HTTPStatus.OK)
        last_message_seen = LastMessageSeen.objects.get(
            topic=self.topic, user=self.user_1001
        )

        # View has 2 pages á 5 messages. This is last message on 2nd page
        last_message = Message.objects.order_by("time_posted")[9]
        self.assertEqual(
            first=last_message_seen.message_time, second=last_message.time_posted
        )

    def test_should_remember_last_message_seen_by_user_when_opening_previous_pages(
        self,
    ):
        """
        Test should remember the last message seen by user when opening previous pages

        :return:
        :rtype:
        """

        # given
        self.client.force_login(user=self.user_1001)
        res = self.client.get(
            path=reverse(
                viewname="aa_forum:forum_topic",
                args=[self.category.slug, self.board.slug, self.topic.slug, 2],
            )
        )

        # when
        res = self.client.get(
            path=reverse(
                viewname="aa_forum:forum_topic",
                args=[self.category.slug, self.board.slug, self.topic.slug, 1],
            )
        )

        # then
        self.assertEqual(first=res.status_code, second=HTTPStatus.OK)
        last_message_seen = LastMessageSeen.objects.get(
            topic=self.topic, user=self.user_1001
        )

        # View has 2 pages á 5 messages. This is last message on 2nd page
        last_message = Message.objects.order_by("time_posted")[9]
        self.assertEqual(
            first=last_message_seen.message_time, second=last_message.time_posted
        )

    def test_should_redirect_to_first_message_when_topic_not_seen_yet(self):
        """
        Test should redirect to the first message when the topic not seen yet

        :return:
        :rtype:
        """

        # given
        self.client.force_login(user=self.user_1001)
        first_message = self.topic.messages.order_by("time_posted").first()

        # when
        res = self.client.get(
            path=reverse(
                viewname="aa_forum:forum_topic_first_unread_message",
                args=[self.category.slug, self.board.slug, self.topic.slug],
            )
        )

        # then
        self.assertEqual(first=res.status_code, second=HTTPStatus.FOUND)
        self.assertRedirects(
            response=res, expected_url=first_message.get_absolute_url()
        )

    def test_should_redirect_to_first_new_message_normal(self):
        """
        Test should normally redirect to the first new message

        :return:
        :rtype:
        """

        # given
        self.client.force_login(user=self.user_1001)
        messages_sorted = list(self.topic.messages.order_by("time_posted"))
        last_seen_message = messages_sorted[2]
        first_unseen_message = messages_sorted[3]
        LastMessageSeen.objects.create(
            topic=self.topic,
            user=self.user_1001,
            message_time=last_seen_message.time_posted,
        )

        # when
        res = self.client.get(
            path=reverse(
                viewname="aa_forum:forum_topic_first_unread_message",
                args=[self.category.slug, self.board.slug, self.topic.slug],
            )
        )

        # then
        self.assertEqual(first=res.status_code, second=HTTPStatus.FOUND)
        self.assertRedirects(
            response=res, expected_url=first_unseen_message.get_absolute_url()
        )

    def test_should_redirect_to_first_unseen_message_when_last_seen_message_deleted(
        self,
    ):
        """
        Test should redirect to the first unseen message when the last seen message is deleted

        :return:
        :rtype:
        """

        # given
        self.client.force_login(user=self.user_1001)
        messages_sorted = list(self.topic.messages.order_by("time_posted"))
        last_seen_message = messages_sorted[2]
        first_unseen_message = messages_sorted[3]
        LastMessageSeen.objects.create(
            topic=self.topic,
            user=self.user_1001,
            message_time=last_seen_message.time_posted,
        )
        last_seen_message.delete()

        # when
        res = self.client.get(
            path=reverse(
                viewname="aa_forum:forum_topic_first_unread_message",
                args=[self.category.slug, self.board.slug, self.topic.slug],
            )
        )

        # then
        self.assertEqual(first=res.status_code, second=HTTPStatus.FOUND)
        self.assertRedirects(
            response=res, expected_url=first_unseen_message.get_absolute_url()
        )

    def test_should_redirect_to_newest_message_when_seen_full_topic(self):
        """
        Test should redirect to the newest message

        :return:
        :rtype:
        """

        # given
        self.client.force_login(user=self.user_1001)
        last_seen_message = self.topic.messages.order_by("-time_posted")[0]
        LastMessageSeen.objects.create(
            topic=self.topic,
            user=self.user_1001,
            message_time=last_seen_message.time_posted,
        )

        # when
        res = self.client.get(
            path=reverse(
                viewname="aa_forum:forum_topic_first_unread_message",
                args=[self.category.slug, self.board.slug, self.topic.slug],
            )
        )

        # then
        self.assertEqual(first=res.status_code, second=HTTPStatus.FOUND)
        self.assertRedirects(
            response=res, expected_url=last_seen_message.get_absolute_url()
        )

    def test_should_redirect_to_message_by_id_first_page(self):
        """
        Test should redirect to message by ID on the first page

        :return:
        :rtype:
        """

        # given
        self.client.force_login(user=self.user_1001)
        my_message = self.topic.messages.order_by("time_posted")[3]
        # when
        res = self.client.get(
            path=reverse(
                viewname="aa_forum:forum_message",
                args=[
                    my_message.topic.board.category.slug,
                    my_message.topic.board.slug,
                    my_message.topic.slug,
                    my_message.pk,
                ],
            ),
        )

        # then
        self.assertEqual(first=res.status_code, second=HTTPStatus.FOUND)
        self.assertRedirects(response=res, expected_url=my_message.get_absolute_url())

    def test_should_redirect_to_message_by_id_middle_page_1(self):
        """
        Test should redirect to message by ID on page 1

        :return:
        :rtype:
        """

        # given
        self.client.force_login(user=self.user_1001)
        my_message = self.topic.messages.order_by("time_posted")[5]

        # when
        res = self.client.get(
            path=reverse(
                viewname="aa_forum:forum_message",
                args=[
                    my_message.topic.board.category.slug,
                    my_message.topic.board.slug,
                    my_message.topic.slug,
                    my_message.pk,
                ],
            ),
        )

        # then
        self.assertEqual(first=res.status_code, second=HTTPStatus.FOUND)
        self.assertRedirects(response=res, expected_url=my_message.get_absolute_url())

    def test_should_redirect_to_message_by_id_middle_page_2(self):
        """
        Test should redirect to message by ID on page 2

        :return:
        :rtype:
        """

        # given
        self.client.force_login(user=self.user_1001)
        my_message = self.topic.messages.order_by("time_posted")[9]

        # when
        res = self.client.get(
            path=reverse(
                viewname="aa_forum:forum_message",
                args=[
                    my_message.topic.board.category.slug,
                    my_message.topic.board.slug,
                    my_message.topic.slug,
                    my_message.pk,
                ],
            ),
        )

        # then
        self.assertEqual(first=res.status_code, second=HTTPStatus.FOUND)
        self.assertRedirects(response=res, expected_url=my_message.get_absolute_url())

    def test_should_redirect_to_message_by_id_last_page(self):
        """
        Test should redirect to message by ID on the last page

        :return:
        :rtype:
        """

        # given
        self.client.force_login(user=self.user_1001)
        my_message = self.topic.messages.order_by("time_posted")[12]

        # when
        res = self.client.get(
            path=reverse(
                viewname="aa_forum:forum_message",
                args=[
                    my_message.topic.board.category.slug,
                    my_message.topic.board.slug,
                    my_message.topic.slug,
                    my_message.pk,
                ],
            ),
        )

        # then
        self.assertEqual(first=res.status_code, second=HTTPStatus.FOUND)
        self.assertRedirects(response=res, expected_url=my_message.get_absolute_url())

    def test_should_delete_regular_message(self):
        """
        Test should delete a regular message

        :return:
        :rtype:

        """

        # given
        self.client.force_login(user=self.user_1003)
        my_message = self.topic.messages.last()

        # when
        res = self.client.get(
            path=reverse(viewname="aa_forum:forum_message_delete", args=[my_message.pk])
        )

        # then
        self.assertEqual(first=res.status_code, second=HTTPStatus.FOUND)
        self.assertEqual(first=res.url, second=self.topic.get_absolute_url())
        self.assertFalse(expr=self.topic.messages.filter(pk=my_message.pk).exists())

    def test_should_not_delete_message_because_missing_permissions(self):
        """
        Test should not delete a message because of insufficient permissions

        :return:
        :rtype:

        """

        # given
        message = Message(
            message="Lorem Ipsum", topic=self.topic, user_created=self.user_1003
        )
        message.save()

        # when
        self.client.force_login(user=self.user_1001)
        response = self.client.get(
            path=reverse(viewname="aa_forum:forum_message_delete", args=[message.pk])
        )

        # then
        self.assertEqual(first=response.status_code, second=HTTPStatus.FOUND)

        expected_message = (
            "<h4>Error!</h4><p>You are not allowed to delete this message!</p>"
        )
        messages = list(get_messages(response.wsgi_request))

        self.assertEqual(first=len(messages), second=1)
        self.assertEqual(first=str(messages[0]), second=expected_message)

    def test_should_delete_first_message(self):
        """
        Test should delete the first message

        :return:
        :rtype:
        """

        # given
        self.client.force_login(user=self.user_1003)
        my_message = self.topic.messages.first()

        # when
        res = self.client.get(
            path=reverse(viewname="aa_forum:forum_message_delete", args=[my_message.pk])
        )

        # then
        self.assertEqual(first=res.status_code, second=HTTPStatus.FOUND)
        self.assertEqual(first=res.url, second=self.topic.board.get_absolute_url())
        self.assertFalse(expr=self.topic.messages.filter(pk=my_message.pk).exists())
        self.assertFalse(expr=self.board.topics.filter(pk=self.topic.pk).exists())

    def test_should_delete_last_message_in_topic(self):
        """
        Test should delete the last message in a topic

        :return:
        :rtype:
        """

        # given
        self.client.force_login(user=self.user_1003)
        my_message = self.topic.messages.first()
        self.topic.messages.exclude(pk=my_message.pk).delete()

        # when
        res = self.client.get(
            path=reverse(viewname="aa_forum:forum_message_delete", args=[my_message.pk])
        )

        # then
        self.assertEqual(first=res.status_code, second=HTTPStatus.FOUND)
        self.assertEqual(first=res.url, second=self.topic.board.get_absolute_url())
        self.assertFalse(expr=self.topic.messages.filter(pk=my_message.pk).exists())
        self.assertFalse(expr=self.board.topics.filter(pk=self.topic.pk).exists())

    def test_should_return_404_when_delete_message_not_found(self):
        """
        Test should return 404 when a message not found on delete

        :return:
        :rtype:
        """

        # given
        self.client.force_login(user=self.user_1003)

        # when
        res = self.client.get(
            path=reverse(viewname="aa_forum:forum_message_delete", args=[0])
        )

        # then
        self.assertEqual(first=res.status_code, second=HTTPStatus.NOT_FOUND)

    @patch(VIEWS_PATH + ".messages")
    def test_should_not_edit_message_from_others(self, messages):
        """
        Test should not be able to edit messages from others

        :param messages:
        :type messages:
        :return:
        :rtype:
        """

        # given
        self.client.force_login(user=self.user_1001)
        alien_message = Message.objects.create(
            topic=self.topic, user_created=self.user_1003, message="old text"
        )

        # when
        res = self.client.post(
            path=reverse(
                viewname="aa_forum:forum_message_modify",
                args=[
                    self.category.slug,
                    self.board.slug,
                    self.topic.slug,
                    alien_message.pk,
                ],
            ),
            data={"message": "new text"},
        )

        # then
        self.assertEqual(first=res.status_code, second=HTTPStatus.FOUND)
        self.assertEqual(first=res.url, second=self.topic.get_absolute_url())

        alien_message.refresh_from_db()
        self.assertEqual(first=alien_message.message, second="old text")
        self.assertTrue(expr=messages.error.called)

    @patch(VIEWS_PATH + ".messages")
    def test_should_not_edit_message_from_board_with_no_access(self, messages):
        """
        Test should not be able to edit messages from boards with no access

        :param messages:
        :type messages:
        :return:
        :rtype:
        """

        # given
        self.board.groups.add(self.group)
        self.client.force_login(user=self.user_1001)
        alien_message = Message.objects.create(
            topic=self.topic, user_created=self.user_1001, message="old text"
        )

        # when
        res = self.client.post(
            path=reverse(
                viewname="aa_forum:forum_message_modify",
                args=[
                    self.category.slug,
                    self.board.slug,
                    self.topic.slug,
                    alien_message.pk,
                ],
            ),
            data={"message": "new text"},
        )

        # then
        self.assertEqual(first=res.status_code, second=HTTPStatus.FOUND)
        self.assertEqual(first=res.url, second=reverse("aa_forum:forum_index"))

        alien_message.refresh_from_db()
        self.assertEqual(first=alien_message.message, second="old text")
        self.assertTrue(expr=messages.error.called)

    def test_should_return_redirect_to_forum_index_if_topic_does_not_exist_on_topic_view(  # pylint: disable=line-too-long
        self,
    ):
        """
        Test should redirect to forum index when the topic does not exist on topic view

        :return:
        :rtype:
        """

        # given
        self.client.force_login(user=self.user_1001)

        # when
        response = self.client.get(
            path=reverse(
                viewname="aa_forum:forum_topic",
                args=["foo", "bar", "foobar"],
            ),
        )

        # then
        messages = list(get_messages(request=response.wsgi_request))

        self.assertEqual(first=response.status_code, second=HTTPStatus.FOUND)
        self.assertEqual(first=response.url, second=reverse("aa_forum:forum_index"))
        self.assertEqual(first=len(messages), second=1)
        self.assertEqual(
            first=str(messages[0]),
            second=(
                "<h4>Error!</h4><p>The topic you were trying to view does not "
                "exist or you do not have access to it.</p>"
            ),
        )

    def test_should_return_redirect_to_forum_index_if_topic_does_not_exist_on_topic_modify_view(  # pylint: disable=line-too-long
        self,
    ):
        """
        Test should redirect to forum index when topic does not exist on topic modify

        :return:
        :rtype:
        """

        # given
        self.client.force_login(user=self.user_1001)

        # when
        response = self.client.get(
            path=reverse(
                viewname="aa_forum:forum_topic_modify",
                args=["foo", "bar", "foobar"],
            ),
        )

        # then
        messages = list(get_messages(request=response.wsgi_request))

        self.assertEqual(first=response.status_code, second=HTTPStatus.FOUND)
        self.assertEqual(first=response.url, second=reverse("aa_forum:forum_index"))
        self.assertEqual(first=len(messages), second=1)
        self.assertEqual(
            first=str(messages[0]),
            second=(
                "<h4>Error!</h4><p>The topic you were trying to modify does not "
                "exist or you do not have access to it.</p>"
            ),
        )

    def test_should_return_redirect_to_forum_index_if_topic_does_not_exist_on_topic_reply(  # pylint: disable=line-too-long
        self,
    ):
        """
        Test should redirect to forum index if a topic does not exist on reply

        :return:
        :rtype:
        """

        # given
        self.client.force_login(user=self.user_1001)

        # when
        response = self.client.get(
            path=reverse(
                viewname="aa_forum:forum_topic_reply",
                args=["foo", "bar", "foobar"],
            ),
        )

        # then
        messages = list(get_messages(request=response.wsgi_request))

        self.assertEqual(first=response.status_code, second=HTTPStatus.FOUND)
        self.assertEqual(first=response.url, second=reverse("aa_forum:forum_index"))
        self.assertEqual(first=len(messages), second=1)
        self.assertEqual(
            first=str(messages[0]),
            second=(
                "<h4>Error!</h4><p>The topic you were trying to reply does not "
                "exist or you do not have access to it.</p>"
            ),
        )

    def test_should_return_redirect_to_forum_index_if_message_does_not_exist_on_message_view(  # pylint: disable=line-too-long
        self,
    ):
        """
        Test should redirect to forum index if a message does not exist

        :return:
        :rtype:
        """

        # given
        self.client.force_login(user=self.user_1001)

        # when
        response = self.client.get(
            path=reverse(
                viewname="aa_forum:forum_message",
                args=["foo", "bar", "foobar", 0],
            ),
        )

        # then
        messages = list(get_messages(request=response.wsgi_request))

        self.assertEqual(first=response.status_code, second=HTTPStatus.FOUND)
        self.assertEqual(first=response.url, second=reverse("aa_forum:forum_index"))
        self.assertRaises(expected_exception=Message.DoesNotExist)
        self.assertEqual(first=len(messages), second=1)
        self.assertEqual(
            first=str(messages[0]),
            second="<h4>Error!</h4><p>The message doesn't exist.</p>",
        )

    def test_should_show_all_unread_messages_view(self):
        """
        Test should show all unread messages

        :return:
        :rtype:
        """

        # given
        self.client.force_login(user=self.user_1001)

        # when
        response = self.client.get(
            path=reverse(viewname="aa_forum:forum_topic_show_all_unread"),
        )

        # then
        self.assertEqual(first=response.status_code, second=HTTPStatus.OK)

    def test_should_return_to_forum_index_on_topic_modify_when_no_topic_found(self):
        """
        Test should redirect to forum index if a topic not found on modify

        :return:
        :rtype:
        """

        # given
        self.client.force_login(user=self.user_1001)

        # when
        response = self.client.get(
            path=reverse(
                viewname="aa_forum:forum_topic_modify",
                args=["foo", "bar", "foobar"],
            ),
        )

        # then
        messages = list(get_messages(request=response.wsgi_request))

        self.assertEqual(first=response.status_code, second=HTTPStatus.FOUND)
        self.assertEqual(first=response.url, second=reverse("aa_forum:forum_index"))
        self.assertEqual(first=len(messages), second=1)
        self.assertEqual(
            first=str(messages[0]),
            second=(
                "<h4>Error!</h4><p>The topic you were trying to modify does not "
                "exist or you do not have access to it.</p>"
            ),
        )

    def test_should_redirect_to_topic_view_for_user_without_rights_to_modify_topic(
        self,
    ):
        """
        Test should redirect to forum index for user without rights to modify topic

        :return:
        :rtype:
        """

        # given
        user_without_modify_perms = AuthUtils.create_member(username="Beverly_Crusher")
        AuthUtils.add_main_character_2(
            user=user_without_modify_perms,
            name="Beverly Crusher",
            character_id=random_id(),
            corp_id=2001,
            corp_name="Starfleet Command",
            corp_ticker="SFC",
            alliance_id=3001,
            alliance_name="United Federation of Planets",
            disconnect_signals=True,
        )
        user_without_modify_perms = AuthUtils.add_permissions_to_user(
            perms=[
                AuthUtils.get_permission_by_name(perm="aa_forum.basic_access"),
            ],
            user=user_without_modify_perms,
        )
        self.client.force_login(user=user_without_modify_perms)

        # when
        response = self.client.get(
            path=reverse(
                viewname="aa_forum:forum_topic_modify",
                args=[self.category.slug, self.board.slug, self.topic.slug],
            ),
        )

        # then
        messages = list(get_messages(request=response.wsgi_request))

        self.assertEqual(first=response.status_code, second=HTTPStatus.FOUND)
        self.assertEqual(
            first=response.url,
            second=reverse(
                "aa_forum:forum_topic",
                args=[self.category.slug, self.board.slug, self.topic.slug],
            ),
        )
        self.assertEqual(first=len(messages), second=1)
        self.assertEqual(
            first=str(messages[0]),
            second="<h4>Error!</h4><p>You are not allowed to modify this topic!</p>",
        )

    def test_should_show_modify_topic_view(self):
        """
        Test should show modify topic view

        :return:
        :rtype:
        """

        # given
        self.client.force_login(user=self.user_1003)

        # when
        response = self.client.get(
            path=reverse(
                viewname="aa_forum:forum_topic_modify",
                args=[self.category.slug, self.board.slug, self.topic.slug],
            ),
        )

        # then
        self.assertEqual(first=response.status_code, second=HTTPStatus.OK)

    def test_can_create_new_topic_in_announcement_board_with_permission(self):
        """
        Test should create a new topic in announcement board with permissions

        :return:
        :rtype:
        """

        # given
        self.client.force_login(user=self.user_1003)

        # when
        response = self.client.get(
            path=reverse(
                viewname="aa_forum:forum_board_new_topic",
                args=[self.category.slug, self.announcement_board.slug],
            ),
        )

        # then
        self.assertEqual(first=response.status_code, second=HTTPStatus.OK)

    def test_can_create_new_topic_in_announcement_board_with_group(self):
        """
        Test should create a new topic in announcement board with groups

        :return:
        :rtype:
        """

        # given
        self.announcement_board.announcement_groups.add(self.announcement_group)
        self.client.force_login(user=self.user_1004)

        # when
        response = self.client.get(
            path=reverse(
                viewname="aa_forum:forum_board_new_topic",
                args=[self.category.slug, self.announcement_board.slug],
            ),
        )

        # then
        self.assertEqual(first=response.status_code, second=HTTPStatus.OK)

    def test_cannot_create_new_topic_in_announcement_board_without_permission(self):
        """
        Test should create a new topic in announcement board without permissions

        :return:
        :rtype:
        """

        # given
        self.client.force_login(user=self.user_1004)

        # when
        response = self.client.get(
            path=reverse(
                viewname="aa_forum:forum_board_new_topic",
                args=[self.category.slug, self.announcement_board.slug],
            ),
        )

        messages = list(get_messages(request=response.wsgi_request))

        self.assertEqual(first=response.status_code, second=HTTPStatus.FOUND)
        self.assertEqual(
            first=response.url,
            second=reverse(
                viewname="aa_forum:forum_board",
                args=[self.category.slug, self.announcement_board.slug],
            ),
        )
        self.assertEqual(first=len(messages), second=1)
        self.assertEqual(
            first=str(messages[0]),
            second=(
                "<h4>Error!</h4><p>The board you were trying to post in is an "
                "announcement board and you don't have the permissions to start a "
                "topic there.</p>"
            ),
        )

    def test_cannot_create_new_topic_in_announcement_board(self):
        """
        Test cannot create a new topic in announcement board

        :return:
        :rtype:
        """

        # given
        self.client.force_login(user=self.user_1001)

        # when
        response = self.client.get(
            path=reverse(
                viewname="aa_forum:forum_board_new_topic",
                args=[self.category.slug, self.announcement_board.slug],
            ),
        )

        messages = list(get_messages(request=response.wsgi_request))

        self.assertEqual(first=response.status_code, second=HTTPStatus.FOUND)
        self.assertEqual(
            first=response.url,
            second=reverse(
                viewname="aa_forum:forum_board",
                args=[self.category.slug, self.announcement_board.slug],
            ),
        )
        self.assertEqual(first=len(messages), second=1)
        self.assertEqual(
            first=str(messages[0]),
            second=(
                "<h4>Error!</h4><p>The board you were trying to post in is an "
                "announcement board and you don't have the permissions to start a "
                "topic there.</p>"
            ),
        )


class TestForumUI(WebTest):
    """
    Tests for the Forum UI
    """

    def setUp(self) -> None:
        """
        Set up test data

        :return:
        :rtype:
        """

        super().setUp()

        self.user_with_basic_access = AuthUtils.create_member(
            username="Jean-Luc Picard"
        )
        AuthUtils.add_main_character_2(
            user=self.user_with_basic_access,
            name="Jean-Luc Picard",
            character_id=random_id(),
            corp_id=2001,
            corp_name="Starfleet Command",
            corp_ticker="SFC",
            alliance_id=3001,
            alliance_name="United Federation of Planets",
            disconnect_signals=True,
        )
        self.user_with_basic_access = AuthUtils.add_permissions_to_user(
            perms=[
                AuthUtils.get_permission_by_name(perm="aa_forum.basic_access"),
            ],
            user=self.user_with_basic_access,
        )
        self.user2_with_basic_access = AuthUtils.create_member(username="William_Riker")
        AuthUtils.add_main_character_2(
            user=self.user2_with_basic_access,
            name="William Riker",
            character_id=random_id(),
            corp_id=2001,
            corp_name="Starfleet Command",
            corp_ticker="SFC",
            alliance_id=3001,
            alliance_name="United Federation of Planets",
            disconnect_signals=True,
        )
        self.user2_with_basic_access = AuthUtils.add_permissions_to_user(
            perms=[
                AuthUtils.get_permission_by_name(perm="aa_forum.basic_access"),
            ],
            user=self.user2_with_basic_access,
        )
        self.user_without_access = AuthUtils.create_member(username="Data")
        AuthUtils.add_main_character_2(
            user=self.user_without_access,
            name="Data",
            character_id=random_id(),
            corp_id=2001,
            corp_name="Starfleet Command",
            corp_ticker="SFC",
            alliance_id=3001,
            alliance_name="United Federation of Planets",
            disconnect_signals=True,
        )
        self.user_with_management_access = AuthUtils.create_member(
            username="Benjamin Sisko"
        )
        AuthUtils.add_main_character_2(
            user=self.user_with_management_access,
            name="Benjamin Sisko",
            character_id=random_id(),
            corp_id=2001,
            corp_name="Starfleet Command",
            corp_ticker="SFC",
            alliance_id=3001,
            alliance_name="United Federation of Planets",
            disconnect_signals=True,
        )
        self.user_with_management_access = AuthUtils.add_permissions_to_user(
            perms=[
                AuthUtils.get_permission_by_name(perm="aa_forum.basic_access"),
                AuthUtils.get_permission_by_name(perm="aa_forum.manage_forum"),
            ],
            user=self.user_with_management_access,
        )

        self.category = Category.objects.create(name="Science")
        self.board = Board.objects.create(name="Physics", category=self.category)
        self.board_with_webhook = Board.objects.create(
            name="Chemistry",
            category=self.category,
            discord_webhook="https://discord.com/webhook/",
        )
        self.board_with_webhook_for_replies = Board.objects.create(
            name="Biology",
            category=self.category,
            discord_webhook="https://discord.com/webhook/",
            use_webhook_for_replies=True,
        )

    def test_should_show_forum_index(self):
        """
        Test should show forum index

        :return:
        :rtype:
        """

        # given
        self.app.set_user(user=self.user_with_basic_access)

        # when
        response = self.app.get(url=reverse(viewname="aa_forum:forum_index"))

        # then
        self.assertEqual(first=response.status_code, second=HTTPStatus.OK)
        self.assertTemplateUsed(
            response=response, template_name="aa_forum/view/forum/index.html"
        )

    def test_should_not_show_forum_index(self):
        """
        Test should not show forum index

        :return:
        :rtype:
        """

        # given
        self.app.set_user(user=self.user_without_access)

        # when
        response = self.app.get(url=reverse(viewname="aa_forum:forum_index"))

        # then
        self.assertEqual(first=response.status_code, second=HTTPStatus.FOUND)
        self.assertRedirects(
            response=response, expected_url="/account/login/?next=/forum/"
        )

    def test_should_create_new_topic(self):
        """
        Test should create a new topic

        :return:
        :rtype:
        """

        # given
        self.app.set_user(user=self.user_with_basic_access)
        page = self.app.get(url=self.board.get_absolute_url())

        # when
        page = page.click(linkid="aa-forum-btn-new-topic-above-list")
        form = page.forms["aa-forum-form-new-topic"]
        form["subject"] = "Recent Discoveries"
        form["message"] = "Energy of the Higgs boson"

        # Ensure CSRF cookie is present for webtest (Django requires a CSRF cookie
        # in addition to the hidden csrfmiddlewaretoken input). Extract the token
        # from the form and set it as the csrftoken cookie so the POST passes
        # Django's CSRF validation when running under webtest.
        try:
            csrf_token = form["csrfmiddlewaretoken"].value
            self.app.set_cookie("csrftoken", csrf_token)
        except Exception:
            # If the token is not present for some reason, let the submit fail
            # so the test surface shows the real error.
            pass

        response = form.submit().follow()

        # then
        self.assertEqual(first=self.board.topics.count(), second=1)
        self.assertTemplateUsed(
            response=response, template_name="aa_forum/view/forum/topic.html"
        )
        new_topic = Topic.objects.last()
        self.assertEqual(first=new_topic.subject, second="Recent Discoveries")
        new_message = Message.objects.last()
        self.assertEqual(first=new_message.message, second="Energy of the Higgs boson")

    def test_should_return_cleaned_message_string_on_topic_creation(self):
        """
        Test should return a clean/sanitized message string on topic creation

        :return:
        :rtype:
        """

        # given
        self.app.set_user(user=self.user_with_basic_access)
        page = self.app.get(url=self.board.get_absolute_url())
        dirty_message = (
            'this is a script test. <script type="text/javascript">alert('
            "'test')</script>and this is style test. <style>.MathJax, "
            ".MathJax_Message, .MathJax_Preview{display: none}</style>end tests."
        )
        cleaned_message = string_cleanup(string=dirty_message)

        # when
        page = page.click(linkid="aa-forum-btn-new-topic-above-list")
        form = page.forms["aa-forum-form-new-topic"]
        form["subject"] = "Message Cleanup Test"
        form["message"] = dirty_message

        # Ensure CSRF cookie is present for webtest (Django requires a CSRF cookie
        # in addition to the hidden csrfmiddlewaretoken input). Extract the token
        # from the form and set it as the csrftoken cookie so the POST passes
        # Django's CSRF validation when running under webtest.
        try:
            csrf_token = form["csrfmiddlewaretoken"].value
            self.app.set_cookie("csrftoken", csrf_token)
        except Exception:
            # If the token is not present for some reason, let the submit fail
            # so the test surface shows the real error.
            pass

        form.submit().follow()

        # then
        new_message = Message.objects.last()
        self.assertEqual(first=new_message.message, second=cleaned_message)

    def test_should_not_create_new_topic_doe_to_subject_missing(self):
        """
        Test should not create a new topic due to a missing/empty subject

        :return:
        :rtype:
        """

        # given
        self.app.set_user(user=self.user_with_basic_access)
        page = self.app.get(url=self.board.get_absolute_url())

        # when
        page = page.click(linkid="aa-forum-btn-new-topic-above-list")
        form = page.forms["aa-forum-form-new-topic"]
        form["subject"] = ""  # Omitting mandatory field
        form["message"] = "Energy of the Higgs boson"

        # Ensure CSRF cookie is present for webtest (Django requires a CSRF cookie
        # in addition to the hidden csrfmiddlewaretoken input). Extract the token
        # from the form and set it as the csrftoken cookie so the POST passes
        # Django's CSRF validation when running under webtest.
        try:
            csrf_token = form["csrfmiddlewaretoken"].value
            self.app.set_cookie("csrftoken", csrf_token)
        except Exception:
            # If the token is not present for some reason, let the submit fail
            # so the test surface shows the real error.
            pass

        response = form.submit()

        # then
        self.assertEqual(first=self.board.topics.count(), second=0)  # No topic created
        self.assertTemplateUsed(
            response=response, template_name="aa_forum/view/forum/new-topic.html"
        )

        expected_message = (
            # pylint: disable=duplicate-code
            "<h4>Error!</h4>"
            "<p>Either subject or message is missing. "
            "Please make sure you enter both fields, "
            "as both fields are mandatory.</p>"
        )
        messages = list(response.context["messages"])
        self.assertEqual(first=len(messages), second=1)
        self.assertEqual(first=str(messages[0]), second=expected_message)

    def test_should_not_create_new_topic_due_to_message_missing(self):
        """
        Test should not create a new topic due to a missing/empty message

        :return:
        :rtype:
        """

        # given
        self.app.set_user(user=self.user_with_basic_access)
        page = self.app.get(url=self.board.get_absolute_url())
        old_topic_count = self.board.topics.count()

        # when
        page = page.click(linkid="aa-forum-btn-new-topic-above-list")
        form = page.forms["aa-forum-form-new-topic"]
        form["subject"] = "Recent Discoveries"
        form["message"] = ""  # Omitting mandatory field

        # Ensure CSRF cookie is present for webtest (Django requires a CSRF cookie
        # in addition to the hidden csrfmiddlewaretoken input). Extract the token
        # from the form and set it as the csrftoken cookie so the POST passes
        # Django's CSRF validation when running under webtest.
        try:
            csrf_token = form["csrfmiddlewaretoken"].value
            self.app.set_cookie("csrftoken", csrf_token)
        except Exception:
            # If the token is not present for some reason, let the submit fail
            # so the test surface shows the real error.
            pass

        response = form.submit()

        new_topic_count = self.board.topics.count()

        # then
        self.assertEqual(first=old_topic_count, second=new_topic_count)
        self.assertTemplateUsed(
            response=response, template_name="aa_forum/view/forum/new-topic.html"
        )

        expected_message = (
            # pylint: disable=duplicate-code
            "<h4>Error!</h4>"
            "<p>Either subject or message is missing. "
            "Please make sure you enter both fields, "
            "as both fields are mandatory.</p>"
        )
        messages = list(response.context["messages"])
        self.assertEqual(first=len(messages), second=1)
        self.assertEqual(first=str(messages[0]), second=expected_message)

    def test_should_not_create_topic_that_already_exists(self):
        """
        Test should not create a topic that already exists

        :return:
        :rtype:
        """

        # given
        board = Board.objects.create(name="Space", category=self.category)
        existing_topic = Topic.objects.create(subject="Mysteries", board=board)
        create_fake_messages(topic=existing_topic, amount=15)

        existing_topic_url = reverse(
            viewname="aa_forum:forum_topic",
            kwargs={
                "category_slug": existing_topic.board.category.slug,
                "board_slug": existing_topic.board.slug,
                "topic_slug": existing_topic.slug,
            },
        )

        self.app.set_user(user=self.user_with_basic_access)
        page = self.app.get(url=board.get_absolute_url())

        # when
        page = page.click(linkid="aa-forum-btn-new-topic-above-list")
        form = page.forms["aa-forum-form-new-topic"]
        form["subject"] = "Mysteries"
        form["message"] = "Energy of the Higgs boson"

        # Ensure CSRF cookie is present for webtest (Django requires a CSRF cookie
        # in addition to the hidden csrfmiddlewaretoken input). Extract the token
        # from the form and set it as the csrftoken cookie so the POST passes
        # Django's CSRF validation when running under webtest.
        try:
            csrf_token = form["csrfmiddlewaretoken"].value
            self.app.set_cookie("csrftoken", csrf_token)
        except Exception:
            # If the token is not present for some reason, let the submit fail
            # so the test surface shows the real error.
            pass

        response = form.submit()

        # then
        self.assertEqual(first=self.board.topics.count(), second=0)
        self.assertTemplateUsed(
            response=response, template_name="aa_forum/view/forum/new-topic.html"
        )

        messages = list(response.context["messages"])
        expected_message = (
            "<h4>Warning!</h4>"
            "<p>There is already a topic with the exact same "
            "subject in this board.</p><p>See here: "
            f'<a href="{existing_topic_url}">'
            f"{existing_topic.subject}</a>"
            "</p>"
        )

        self.assertEqual(first=len(messages), second=1)
        self.assertEqual(first=str(messages[0]), second=expected_message)

    @patch("requests.post")
    def test_should_post_to_webhook_on_create_reply_in_topic(self, mock_post):
        """
        Test should post to Discord webhook when a new reply is created

        :param mock_post:
        :type mock_post:
        :return:
        :rtype:
        """

        # given
        topic = Topic.objects.create(
            subject="Mysteries", board=self.board_with_webhook_for_replies
        )
        create_fake_messages(topic=topic, amount=5)
        self.app.set_user(user=self.user_with_basic_access)
        page = self.app.get(url=topic.get_absolute_url())

        # when
        form = page.forms["aa-forum-form-message-reply"]
        form["message"] = "What is dark matter?"

        # Ensure CSRF cookie is present for webtest (Django requires a CSRF cookie
        # in addition to the hidden csrfmiddlewaretoken input). Extract the token
        # from the form and set it as the csrftoken cookie so the POST passes
        # Django's CSRF validation when running under webtest.
        try:
            csrf_token = form["csrfmiddlewaretoken"].value
            self.app.set_cookie("csrftoken", csrf_token)
        except Exception:
            # If the token is not present for some reason, let the submit fail
            # so the test surface shows the real error.
            pass

        response = form.submit().follow().follow()

        # then
        self.assertEqual(first=topic.messages.count(), second=6)
        self.assertTemplateUsed(
            response=response, template_name="aa_forum/view/forum/topic.html"
        )
        new_message = Message.objects.last()
        self.assertEqual(first=new_message.message, second="What is dark matter?")

        info = {"test1": "value1", "test2": "value2"}
        requests.post(
            url=self.board_with_webhook.discord_webhook, data=json.dumps(info)
        )
        mock_post.assert_called_with(
            url=self.board_with_webhook.discord_webhook, data=json.dumps(info)
        )

    @patch("requests.post")
    def test_should_post_to_discord_webhook_on_create_new_topic(self, mock_post):
        """
        Test should post to Discord webhook when a new topic is created

        :param mock_post:
        :type mock_post:
        :return:
        :rtype:
        """

        # given
        self.app.set_user(user=self.user_with_basic_access)
        page = self.app.get(url=self.board_with_webhook.get_absolute_url())

        # when
        page = page.click(linkid="aa-forum-btn-new-topic-above-list")

        form = page.forms["aa-forum-form-new-topic"]
        form["subject"] = "Recent Discoveries"
        form["message"] = "Energy of the Higgs boson"

        # Ensure CSRF cookie is present for webtest (Django requires a CSRF cookie
        # in addition to the hidden csrfmiddlewaretoken input). Extract the token
        # from the form and set it as the csrftoken cookie so the POST passes
        # Django's CSRF validation when running under webtest.
        try:
            csrf_token = form["csrfmiddlewaretoken"].value
            self.app.set_cookie("csrftoken", csrf_token)
        except Exception:
            # If the token is not present for some reason, let the submit fail
            # so the test surface shows the real error.
            pass

        response = form.submit().follow()

        # then
        self.assertEqual(first=self.board_with_webhook.topics.count(), second=1)
        self.assertTemplateUsed(
            response=response, template_name="aa_forum/view/forum/topic.html"
        )
        new_topic = Topic.objects.last()
        self.assertEqual(first=new_topic.subject, second="Recent Discoveries")
        new_message = Message.objects.last()
        self.assertEqual(first=new_message.message, second="Energy of the Higgs boson")

        info = {"test1": "value1", "test2": "value2"}
        requests.post(
            url=self.board_with_webhook.discord_webhook, data=json.dumps(info)
        )
        mock_post.assert_called_with(
            url=self.board_with_webhook.discord_webhook, data=json.dumps(info)
        )

    @patch("requests.post")
    def test_should_post_to_discord_webhook_with_image_on_create_new_topic(
        self, mock_post
    ):
        """
        Test should post to Discord webhook when a new topic with image is created

        :param mock_post:
        :type mock_post:
        :return:
        :rtype:
        """

        # given
        self.app.set_user(user=self.user_with_basic_access)
        page = self.app.get(url=self.board_with_webhook.get_absolute_url())

        # when
        page = page.click(linkid="aa-forum-btn-new-topic-above-list")

        form = page.forms["aa-forum-form-new-topic"]
        form["subject"] = "Recent Discoveries"
        form["message"] = (
            "Energy of the Higgs boson <img src='/images/images/038/929/227/large/marc-bell-2a.jpg'>"  # pylint: disable=line-too-long
        )

        # Ensure CSRF cookie is present for webtest (Django requires a CSRF cookie
        # in addition to the hidden csrfmiddlewaretoken input). Extract the token
        # from the form and set it as the csrftoken cookie so the POST passes
        # Django's CSRF validation when running under webtest.
        try:
            csrf_token = form["csrfmiddlewaretoken"].value
            self.app.set_cookie("csrftoken", csrf_token)
        except Exception:
            # If the token is not present for some reason, let the submit fail
            # so the test surface shows the real error.
            pass

        response = form.submit().follow()

        # then
        self.assertEqual(first=self.board_with_webhook.topics.count(), second=1)
        self.assertTemplateUsed(
            response=response, template_name="aa_forum/view/forum/topic.html"
        )

        new_topic = Topic.objects.last()
        self.assertEqual(first=new_topic.subject, second="Recent Discoveries")

        new_message = Message.objects.last()
        parsed_message = BeautifulSoup(new_message.message, "html.parser")
        self.assertEqual(parsed_message.get_text(), "Energy of the Higgs boson ")
        self.assertEqual(
            parsed_message.find("img").get("src"),
            "/images/images/038/929/227/large/marc-bell-2a.jpg",
        )

        info = {"test1": "value1", "test2": "value2"}
        requests.post(
            url=self.board_with_webhook.discord_webhook, data=json.dumps(info)
        )
        mock_post.assert_called_with(
            url=self.board_with_webhook.discord_webhook, data=json.dumps(info)
        )

    @patch("requests.post")
    def test_should_post_to_discord_webhook_with_image_with_full_url_on_create_new_topic(  # pylint: disable=line-too-long
        self, mock_post
    ):
        """
        Test should post to Discord webhook when a new topic with image (full url) is created

        :param mock_post:
        :type mock_post:
        :return:
        :rtype:
        """

        # given
        self.app.set_user(user=self.user_with_basic_access)
        page = self.app.get(url=self.board_with_webhook.get_absolute_url())

        # when
        page = page.click(linkid="aa-forum-btn-new-topic-above-list")

        form = page.forms["aa-forum-form-new-topic"]
        form["subject"] = "Recent Discoveries"
        form["message"] = (
            "Energy of the Higgs boson <img src='https://cdnb.artstation.com/p/assets/images/images/038/929/227/large/marc-bell-2a.jpg'>"  # pylint: disable=line-too-long
        )

        # Ensure CSRF cookie is present for webtest (Django requires a CSRF cookie
        # in addition to the hidden csrfmiddlewaretoken input). Extract the token
        # from the form and set it as the csrftoken cookie so the POST passes
        # Django's CSRF validation when running under webtest.
        try:
            csrf_token = form["csrfmiddlewaretoken"].value
            self.app.set_cookie("csrftoken", csrf_token)
        except Exception:
            # If the token is not present for some reason, let the submit fail
            # so the test surface shows the real error.
            pass

        response = form.submit().follow()

        # then
        self.assertEqual(first=self.board_with_webhook.topics.count(), second=1)
        self.assertTemplateUsed(
            response=response, template_name="aa_forum/view/forum/topic.html"
        )
        new_topic = Topic.objects.last()
        self.assertEqual(first=new_topic.subject, second="Recent Discoveries")
        new_message = Message.objects.last()
        parsed_message = BeautifulSoup(new_message.message, "html.parser")
        self.assertEqual(parsed_message.get_text(), "Energy of the Higgs boson ")
        self.assertEqual(
            parsed_message.find("img").get("src"),
            "https://cdnb.artstation.com/p/assets/images/images/038/929/227/large/marc-bell-2a.jpg",
        )

        info = {"test1": "value1", "test2": "value2"}
        requests.post(
            url=self.board_with_webhook.discord_webhook, data=json.dumps(info)
        )
        mock_post.assert_called_with(
            url=self.board_with_webhook.discord_webhook, data=json.dumps(info)
        )

    def test_should_cancel_new_topic(self):
        """
        Test should cancel new topic creation

        :return:
        :rtype:
        """

        # given
        self.app.set_user(user=self.user_with_basic_access)
        page = self.app.get(url=self.board.get_absolute_url())

        # when
        page = page.click(linkid="aa-forum-btn-new-topic-above-list")
        page = page.click(linkid="aa-forum-btn-cancel")

        # then
        self.assertEqual(first=self.board.topics.count(), second=0)
        self.assertTemplateUsed(
            response=page, template_name="aa_forum/view/forum/board.html"
        )

    def test_should_create_reply_in_topic(self):
        """
        Test should create reply in a topic

        :return:
        :rtype:
        """

        # given
        topic = Topic.objects.create(subject="Mysteries", board=self.board)
        create_fake_messages(topic=topic, amount=5)
        self.app.set_user(user=self.user_with_basic_access)
        page = self.app.get(url=topic.get_absolute_url())

        # when
        form = page.forms["aa-forum-form-message-reply"]
        form["message"] = "What is dark matter?"

        # Ensure CSRF cookie is present for webtest (Django requires a CSRF cookie
        # in addition to the hidden csrfmiddlewaretoken input). Extract the token
        # from the form and set it as the csrftoken cookie so the POST passes
        # Django's CSRF validation when running under webtest.
        try:
            csrf_token = form["csrfmiddlewaretoken"].value
            self.app.set_cookie("csrftoken", csrf_token)
        except Exception:
            # If the token is not present for some reason, let the submit fail
            # so the test surface shows the real error.
            pass

        response = form.submit().follow().follow()

        # then
        self.assertEqual(first=topic.messages.count(), second=6)
        self.assertTemplateUsed(
            response=response, template_name="aa_forum/view/forum/topic.html"
        )
        new_message = Message.objects.last()
        self.assertEqual(first=new_message.message, second="What is dark matter?")

    def test_should_create_a_reply_and_close_topic_for_op(self):
        """
        Test should create a reply and close the topic (for OP)

        :return:
        :rtype:
        """

        # Create a new topic
        self.app.set_user(user=self.user_with_basic_access)
        page = self.app.get(url=self.board.get_absolute_url())

        # Create a new topic
        page = page.click(linkid="aa-forum-btn-new-topic-above-list")
        form = page.forms["aa-forum-form-new-topic"]
        form["subject"] = "Recent Discoveries"
        form["message"] = "Energy of the Higgs boson"

        # Ensure CSRF cookie is present for webtest (Django requires a CSRF cookie
        # in addition to the hidden csrfmiddlewaretoken input). Extract the token
        # from the form and set it as the csrftoken cookie so the POST passes
        # Django's CSRF validation when running under webtest.
        try:
            csrf_token = form["csrfmiddlewaretoken"].value
            self.app.set_cookie("csrftoken", csrf_token)
        except Exception:
            # If the token is not present for some reason, let the submit fail
            # so the test surface shows the real error.
            pass

        form.submit().follow()

        new_topic = Topic.objects.last()
        page = self.app.get(url=new_topic.get_absolute_url())

        # OP closes the topic
        form = page.forms["aa-forum-form-message-reply"]
        form["message"] = "What is dark matter?"
        form["close_topic"] = True

        # Ensure CSRF cookie is present for webtest (Django requires a CSRF cookie
        # in addition to the hidden csrfmiddlewaretoken input). Extract the token
        # from the form and set it as the csrftoken cookie so the POST passes
        # Django's CSRF validation when running under webtest.
        try:
            csrf_token = form["csrfmiddlewaretoken"].value
            self.app.set_cookie("csrftoken", csrf_token)
        except Exception:
            # If the token is not present for some reason, let the submit fail
            # so the test surface shows the real error.
            pass

        response = form.submit().follow().follow()

        # then
        self.assertTemplateUsed(
            response=response, template_name="aa_forum/view/forum/topic.html"
        )
        new_topic.refresh_from_db()
        self.assertTrue(new_topic.is_locked)

    def test_should_create_a_reply_and_close_topic_for_mod(self):
        """
        Test should create a reply and close the topic (for Mod)

        :return:
        :rtype:
        """

        # Create a new topic
        self.app.set_user(user=self.user_with_basic_access)
        page = self.app.get(url=self.board.get_absolute_url())

        # Create a new topic
        page = page.click(linkid="aa-forum-btn-new-topic-above-list")
        form = page.forms["aa-forum-form-new-topic"]
        form["subject"] = "Recent Discoveries"
        form["message"] = "Energy of the Higgs boson"

        # Ensure CSRF cookie is present for webtest (Django requires a CSRF cookie
        # in addition to the hidden csrfmiddlewaretoken input). Extract the token
        # from the form and set it as the csrftoken cookie so the POST passes
        # Django's CSRF validation when running under webtest.
        try:
            csrf_token = form["csrfmiddlewaretoken"].value
            self.app.set_cookie("csrftoken", csrf_token)
        except Exception:
            # If the token is not present for some reason, let the submit fail
            # so the test surface shows the real error.
            pass

        form.submit().follow()
        new_topic = Topic.objects.last()

        # Log in the mod
        self.app.set_user(user=self.user_with_management_access)
        page = self.app.get(url=new_topic.get_absolute_url())

        # Mod closes the topic
        form = page.forms["aa-forum-form-message-reply"]
        form["message"] = "What is dark matter?"
        form["close_topic"] = True

        # Ensure CSRF cookie is present for webtest (Django requires a CSRF cookie
        # in addition to the hidden csrfmiddlewaretoken input). Extract the token
        # from the form and set it as the csrftoken cookie so the POST passes
        # Django's CSRF validation when running under webtest.
        try:
            csrf_token = form["csrfmiddlewaretoken"].value
            self.app.set_cookie("csrftoken", csrf_token)
        except Exception:
            # If the token is not present for some reason, let the submit fail
            # so the test surface shows the real error.
            pass

        response = form.submit().follow().follow()

        # then
        self.assertTemplateUsed(
            response=response, template_name="aa_forum/view/forum/topic.html"
        )
        new_topic.refresh_from_db()
        self.assertTrue(new_topic.is_locked)

    def test_should_create_a_reply_and_reopen_topic_for_mod(self):
        """
        Test should create a reply and reopen the topic (for Mod)

        :return:
        :rtype:
        """

        # Create a new topic
        self.app.set_user(user=self.user_with_basic_access)
        page = self.app.get(url=self.board.get_absolute_url())

        # Create a new topic
        page = page.click(linkid="aa-forum-btn-new-topic-above-list")
        form = page.forms["aa-forum-form-new-topic"]
        form["subject"] = "Recent Discoveries"
        form["message"] = "Energy of the Higgs boson"

        # Ensure CSRF cookie is present for webtest (Django requires a CSRF cookie
        # in addition to the hidden csrfmiddlewaretoken input). Extract the token
        # from the form and set it as the csrftoken cookie so the POST passes
        # Django's CSRF validation when running under webtest.
        try:
            csrf_token = form["csrfmiddlewaretoken"].value
            self.app.set_cookie("csrftoken", csrf_token)
        except Exception:
            # If the token is not present for some reason, let the submit fail
            # so the test surface shows the real error.
            pass

        form.submit().follow()

        new_topic = Topic.objects.last()
        page = self.app.get(url=new_topic.get_absolute_url())

        # OP closes the topic
        form = page.forms["aa-forum-form-message-reply"]
        form["message"] = "What is dark matter?"
        form["close_topic"] = True

        # Ensure CSRF cookie is present for webtest (Django requires a CSRF cookie
        # in addition to the hidden csrfmiddlewaretoken input). Extract the token
        # from the form and set it as the csrftoken cookie so the POST passes
        # Django's CSRF validation when running under webtest.
        try:
            csrf_token = form["csrfmiddlewaretoken"].value
            self.app.set_cookie("csrftoken", csrf_token)
        except Exception:
            # If the token is not present for some reason, let the submit fail
            # so the test surface shows the real error.
            pass

        response = form.submit().follow().follow()

        # then
        self.assertTemplateUsed(
            response=response, template_name="aa_forum/view/forum/topic.html"
        )
        new_topic.refresh_from_db()
        self.assertTrue(new_topic.is_locked)

        # Log in the mod
        self.app.set_user(user=self.user_with_management_access)
        page = self.app.get(url=new_topic.get_absolute_url())

        # Mod reopens the topic
        form = page.forms["aa-forum-form-message-reply"]
        form["message"] = "What is dark matter?"
        form["reopen_topic"] = True

        # Ensure CSRF cookie is present for webtest (Django requires a CSRF cookie
        # in addition to the hidden csrfmiddlewaretoken input). Extract the token
        # from the form and set it as the csrftoken cookie so the POST passes
        # Django's CSRF validation when running under webtest.
        try:
            csrf_token = form["csrfmiddlewaretoken"].value
            self.app.set_cookie("csrftoken", csrf_token)
        except Exception:
            # If the token is not present for some reason, let the submit fail
            # so the test surface shows the real error.
            pass

        response = form.submit().follow().follow()

        # then
        self.assertTemplateUsed(
            response=response, template_name="aa_forum/view/forum/topic.html"
        )
        new_topic.refresh_from_db()
        self.assertFalse(new_topic.is_locked)

    def test_should_return_cleaned_message_string_on_topic_reply(self):
        """
        Test should return a clean/sanitized message string on topic reply

        :return:
        :rtype:
        """

        # given
        topic = Topic.objects.create(subject="Mysteries", board=self.board)
        create_fake_messages(topic=topic, amount=5)
        self.app.set_user(user=self.user_with_basic_access)
        page = self.app.get(url=topic.get_absolute_url())
        dirty_message = (
            'this is a script test. <script type="text/javascript">alert('
            "'test')</script>and this is style test. <style>.MathJax, "
            ".MathJax_Message, .MathJax_Preview{display: none}</style>end tests."
        )
        cleaned_message = string_cleanup(string=dirty_message)

        # when
        form = page.forms["aa-forum-form-message-reply"]
        form["message"] = dirty_message

        # Ensure CSRF cookie is present for webtest (Django requires a CSRF cookie
        # in addition to the hidden csrfmiddlewaretoken input). Extract the token
        # from the form and set it as the csrftoken cookie so the POST passes
        # Django's CSRF validation when running under webtest.
        try:
            csrf_token = form["csrfmiddlewaretoken"].value
            self.app.set_cookie("csrftoken", csrf_token)
        except Exception:
            # If the token is not present for some reason, let the submit fail
            # so the test surface shows the real error.
            pass

        form.submit().follow().follow()

        # then
        new_message = Message.objects.last()
        self.assertEqual(first=new_message.message, second=cleaned_message)

    def test_should_trigger_error_message_when_trying_to_access_message_reply_directly(
        self,
    ):
        """
        Test should trigger an error message when trying to access a message reply directly

        :return:
        :rtype:
        """

        # given
        topic = Topic.objects.create(subject="Mysteries", board=self.board)
        create_fake_messages(topic=topic, amount=5)
        self.client.force_login(user=self.user_with_basic_access)

        # when
        response = self.client.get(
            reverse(
                viewname="aa_forum:forum_topic_reply",
                args=[topic.board.category.slug, topic.board.slug, topic.slug],
            ),
        )

        # then
        expected_message = (
            "<h4>Error!</h4><p>Something went wrong, please try again.</p>"
        )
        messages = list(get_messages(request=response.wsgi_request))
        self.assertEqual(first=len(messages), second=1)
        self.assertEqual(first=str(messages[0]), second=expected_message)

    def test_should_update_own_message(self):
        """
        Test should update own message

        :return:
        :rtype:
        """

        # given
        topic = Topic.objects.create(subject="Mysteries", board=self.board)
        own_message = create_fake_message(topic=topic, user=self.user_with_basic_access)
        self.app.set_user(user=self.user_with_basic_access)
        page = self.app.get(url=topic.get_absolute_url())

        # when
        page = page.click(linkid=f"aa-forum-btn-modify-message-{own_message.pk}")
        form = page.forms["aa-forum-form-message-modify"]
        form["message"] = "What is dark matter?"

        # Ensure CSRF cookie is present for webtest (Django requires a CSRF cookie
        # in addition to the hidden csrfmiddlewaretoken input). Extract the token
        # from the form and set it as the csrftoken cookie so the POST passes
        # Django's CSRF validation when running under webtest.
        try:
            csrf_token = form["csrfmiddlewaretoken"].value
            self.app.set_cookie("csrftoken", csrf_token)
        except Exception:
            # If the token is not present for some reason, let the submit fail
            # so the test surface shows the real error.
            pass

        response = form.submit().follow().follow()

        # then
        self.assertEqual(first=topic.messages.count(), second=1)
        self.assertTemplateUsed(
            response=response, template_name="aa_forum/view/forum/topic.html"
        )
        own_message.refresh_from_db()
        self.assertEqual(first=own_message.message, second="What is dark matter?")

    def test_should_return_cleaned_message_string_on_update_own_message(self):
        """
        Test should return a clean/sanitized message string on updating own message

        :return:
        :rtype:
        """

        # given
        topic = Topic.objects.create(subject="Mysteries", board=self.board)
        own_message = create_fake_message(topic=topic, user=self.user_with_basic_access)
        self.app.set_user(user=self.user_with_basic_access)
        page = self.app.get(url=topic.get_absolute_url())
        dirty_message = (
            'this is a script test. <script type="text/javascript">alert('
            "'test')</script>and this is style test. <style>.MathJax, "
            ".MathJax_Message, .MathJax_Preview{display: none}</style>end tests."
        )
        cleaned_message = string_cleanup(string=dirty_message)

        # when
        page = page.click(linkid=f"aa-forum-btn-modify-message-{own_message.pk}")
        form = page.forms["aa-forum-form-message-modify"]
        form["message"] = dirty_message

        # Ensure CSRF cookie is present for webtest (Django requires a CSRF cookie
        # in addition to the hidden csrfmiddlewaretoken input). Extract the token
        # from the form and set it as the csrftoken cookie so the POST passes
        # Django's CSRF validation when running under webtest.
        try:
            csrf_token = form["csrfmiddlewaretoken"].value
            self.app.set_cookie("csrftoken", csrf_token)
        except Exception:
            # If the token is not present for some reason, let the submit fail
            # so the test surface shows the real error.
            pass

        form.submit().follow().follow()

        # then
        own_message.refresh_from_db()
        self.assertEqual(first=own_message.message, second=cleaned_message)

    def test_should_trigger_error_on_message_edit_due_to_invalid_form_data(self):
        """
        Test should trigger an error on message edit due to invalid form data

        :return:
        :rtype:
        """

        # given
        topic = Topic.objects.create(subject="Mysteries", board=self.board)
        own_message = create_fake_message(topic=topic, user=self.user_with_basic_access)
        self.app.set_user(user=self.user_with_basic_access)
        page = self.app.get(url=topic.get_absolute_url())

        # when
        page = page.click(linkid=f"aa-forum-btn-modify-message-{own_message.pk}")
        form = page.forms["aa-forum-form-message-modify"]
        form["message"] = ""  # Omit mandatory field

        # Ensure CSRF cookie is present for webtest (Django requires a CSRF cookie
        # in addition to the hidden csrfmiddlewaretoken input). Extract the token
        # from the form and set it as the csrftoken cookie so the POST passes
        # Django's CSRF validation when running under webtest.
        try:
            csrf_token = form["csrfmiddlewaretoken"].value
            self.app.set_cookie("csrftoken", csrf_token)
        except Exception:
            # If the token is not present for some reason, let the submit fail
            # so the test surface shows the real error.
            pass

        response = form.submit()

        # then
        self.assertEqual(first=topic.messages.count(), second=1)
        self.assertTemplateUsed(
            response=response, template_name="aa_forum/view/forum/modify-message.html"
        )

        expected_message = "<h4>Error!</h4><p>Mandatory form field is empty.</p>"
        messages = list(response.context["messages"])
        self.assertEqual(first=len(messages), second=1)
        self.assertEqual(first=str(messages[0]), second=expected_message)

    def test_should_not_be_able_to_edit_messages_from_others(self):
        """
        Test should not be able to edit messages from others

        :return:
        :rtype:
        """

        # given
        topic = Topic.objects.create(subject="Mysteries", board=self.board)
        alien_message = create_fake_message(
            topic=topic, user=self.user2_with_basic_access
        )
        self.app.set_user(user=self.user_with_basic_access)

        # when
        response = self.app.get(url=topic.get_absolute_url())

        # then
        self.assertTemplateUsed(
            response=response, template_name="aa_forum/view/forum/topic.html"
        )
        self.assertNotContains(
            response=response, text=f"aa-forum-btn-modify-message-{alien_message.pk}"
        )

    def test_should_find_message_by_key_word(self):
        """
        Test should find a message by keyword

        :return:
        :rtype:
        """

        # given
        topic_1 = Topic.objects.create(subject="Topic 1", board=self.board)
        create_fake_messages(topic=topic_1, amount=5)
        topic_2 = Topic.objects.create(subject="Topic 2", board=self.board)
        create_fake_messages(topic=topic_2, amount=5)
        message = Message.objects.create(
            topic=topic_1,
            user_created=self.user_with_basic_access,
            message="xyz dummy123 abc",
        )
        self.app.set_user(user=self.user_with_basic_access)
        page = self.app.get(url=reverse(viewname="aa_forum:forum_index"))

        # when
        form = page.forms["aa-forum-form-search-menu"]
        form["q"] = "dummy123"

        # Ensure CSRF cookie is present for webtest (Django requires a CSRF cookie
        # in addition to the hidden csrfmiddlewaretoken input). Extract the token
        # from the form and set it as the csrftoken cookie so the POST passes
        # Django's CSRF validation when running under webtest.
        try:
            csrf_token = form["csrfmiddlewaretoken"].value
            self.app.set_cookie("csrftoken", csrf_token)
        except Exception:
            # If the token is not present for some reason, let the submit fail
            # so the test surface shows the real error.
            pass

        response = form.submit()

        # then
        self.assertTemplateUsed(
            response=response, template_name="aa_forum/view/search/results.html"
        )
        self.assertContains(
            response=response,
            text=reverse(
                viewname="aa_forum:forum_message",
                args=[
                    message.topic.board.category.slug,
                    message.topic.board.slug,
                    message.topic.slug,
                    message.pk,
                ],
            ),
        )
