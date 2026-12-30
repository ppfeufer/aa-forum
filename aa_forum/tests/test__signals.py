"""
Test signals for the aa_forum app
"""

# Alliance Auth
from allianceauth.groupmanagement.models import Group
from allianceauth.tests.auth_utils import AuthUtils
from allianceauth.utils.testing import NoSocketsTestCase

# AA Forum
from aa_forum.models import Board, Category
from aa_forum.tests.fixtures.randomise import random_id

MODELS_PATH = "aa_forum.models"


class TestBoard(NoSocketsTestCase):
    """
    Test signals for Board
    """

    def setUp(self) -> None:
        """
        Setup

        :return:
        :rtype:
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
        self.group = Group.objects.create(name="Starfleet Officers")
        self.category = Category.objects.create(name="Science")

    def test_should_set_parent_board_access_restriction(self):
        """
        Test that a child board inherits the groups from its parent board on creation

        :return:
        :rtype:
        """

        board = Board.objects.create(name="Physics", category=self.category)
        board.groups.add(self.group)
        board_2 = Board.objects.create(
            name="Thermal Theories", category=self.category, parent_board=board
        )

        self.assertEqual(first=list(board_2.groups.all()), second=[self.group])

    def test_should_set_child_board_access_restriction(self):
        """
        Test that a child parent board passes down its group restriction to
        its child on save

        :return:
        :rtype:
        """

        board = Board.objects.create(name="Physics", category=self.category)
        board_2 = Board.objects.create(
            name="Thermal Theories", category=self.category, parent_board=board
        )
        board.groups.add(self.group)
        board.save()

        self.assertEqual(first=list(board_2.groups.all()), second=[self.group])
