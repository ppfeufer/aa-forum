"""
Test managers
"""

# Alliance Auth
from allianceauth.groupmanagement.models import Group
from allianceauth.tests.auth_utils import AuthUtils
from allianceauth.utils.testing import NoSocketsTestCase

# AA Forum
from aa_forum.models import Board, Category, Topic
from aa_forum.tests.fixtures.messages import create_fake_message
from aa_forum.tests.fixtures.randomise import random_id


class TestBoard(NoSocketsTestCase):
    """
    Tests for board manager
    """

    def setUp(self) -> None:
        """
        Set up groups and categories

        :return:
        :rtype:
        """

        super().setUp()
        self.group = Group.objects.create(name="Starfleet Officers")
        self.category = Category.objects.create(name="Science")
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

    def test_should_return_board_with_no_groups(self):
        """
        Test should return board with no groups

        :return:
        :rtype:
        """

        # given
        board = Board.objects.create(name="Physics", category=self.category)

        # when
        result = Board.objects.user_has_access(user=self.user)

        # then
        self.assertIn(member=board, container=result)

    def test_should_return_board_for_group_member(self):
        """
        Test should return board for group member

        :return:
        :rtype:
        """

        # given
        board = Board.objects.create(name="Physics", category=self.category)
        board.groups.add(self.group)
        self.user.groups.add(self.group)

        # when
        result = Board.objects.user_has_access(user=self.user)

        # then
        self.assertIn(member=board, container=result)

    def test_should_not_return_board_for_non_group_member(self):
        """
        Test should not return board for non group member

        :return:
        :rtype:
        """

        # given
        board = Board.objects.create(name="Physics", category=self.category)
        board.groups.add(self.group)

        # when
        result = Board.objects.user_has_access(user=self.user)

        # then
        self.assertNotIn(member=board, container=result)


class TestTopic(NoSocketsTestCase):
    """
    Tests for topic manager
    """

    def setUp(self) -> None:
        """
        Set up groups and categories

        :return:
        :rtype:
        """

        super().setUp()
        self.group = Group.objects.create(name="Starfleet Officers")
        self.category = Category.objects.create(name="Science")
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
        self.board = Board.objects.create(
            name="Physics",
            category=self.category,
        )

    def test_should_return_topic_normally_1(self):
        """
        Test should return a topic normally (test with keyword arguments)

        :return:
        :rtype:
        """

        # given
        topic = Topic.objects.create(subject="Mysteries", board=self.board)
        create_fake_message(topic=topic, user=self.user)

        # when
        result = Topic.objects.get_from_slugs(
            category_slug=str(self.category.slug),
            board_slug=str(self.board.slug),
            topic_slug=str(topic.slug),
            user=self.user,
        )

        # then
        self.assertEqual(first=result, second=topic)

    def test_should_return_topic_normally_2(self):
        """
        Test should return a topic normally (test with positional arguments)

        :return:
        :rtype:
        """

        # given
        topic = Topic.objects.create(subject="Mysteries", board=self.board)
        create_fake_message(topic=topic, user=self.user)

        # when
        result = Topic.objects.get_from_slugs(
            self.category.slug,
            self.board.slug,
            topic.slug,
            self.user,
        )

        # then
        self.assertEqual(first=result, second=topic)

    def test_should_return_none_if_not_found_1(self):
        """
        Test should return None if not found (invalid topic slug)

        :return:
        :rtype:
        """

        # given
        topic = Topic.objects.create(subject="Mysteries", board=self.board)
        create_fake_message(topic=topic, user=self.user)

        # when
        result = Topic.objects.get_from_slugs(
            category_slug=self.category.slug,
            board_slug=self.board.slug,
            topic_slug="invalid",
            user=self.user,
        )

        # then
        self.assertIsNone(obj=result)

    def test_should_return_none_if_not_found_2(self):
        """
        Test should return None if not found (invalid board slug)

        :return:
        :rtype:
        """

        # given
        topic = Topic.objects.create(subject="Mysteries", board=self.board)
        create_fake_message(topic=topic, user=self.user)

        # when
        result = Topic.objects.get_from_slugs(
            category_slug=self.category.slug,
            board_slug="invalid",
            topic_slug=topic.slug,
            user=self.user,
        )

        # then
        self.assertIsNone(obj=result)

    def test_should_return_none_if_not_found_3(self):
        """
        Test should return None if not found (invalid category slug)

        :return:
        :rtype:
        """

        # given
        topic = Topic.objects.create(subject="Mysteries", board=self.board)
        create_fake_message(topic=topic, user=self.user)

        # when
        result = Topic.objects.get_from_slugs(
            category_slug="invalid",
            board_slug=self.board.slug,
            topic_slug=topic.slug,
            user=self.user,
        )

        # then
        self.assertIsNone(obj=result)

    def test_should_return_restricted_topic_for_group_members(self):
        """
        Test should return a restricted topic for group members

        :return:
        :rtype:
        """

        # given
        topic = Topic.objects.create(subject="Mysteries", board=self.board)
        self.user.groups.add(self.group)
        self.board.groups.add(self.group)
        create_fake_message(topic=topic, user=self.user)

        # when
        result = Topic.objects.get_from_slugs(
            category_slug=self.category.slug,
            board_slug=self.board.slug,
            topic_slug=topic.slug,
            user=self.user,
        )

        # then
        self.assertEqual(first=result, second=topic)

    def test_should_not_return_restricted_topic_for_non_group_members(self):
        """
        Test should not return a restricted topic for non group members

        :return:
        :rtype:
        """

        # given
        topic = Topic.objects.create(subject="Mysteries", board=self.board)
        self.board.groups.add(self.group)
        create_fake_message(topic=topic, user=self.user)

        # when
        result = Topic.objects.get_from_slugs(
            category_slug=self.category.slug,
            board_slug=self.board.slug,
            topic_slug=topic.slug,
            user=self.user,
        )

        # then
        self.assertIsNone(obj=result)
