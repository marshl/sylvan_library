"""
Unit tests for the cards module
"""

import datetime
import uuid
from typing import Dict, Any, List, Optional

from django.test import TestCase

from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from sylvan_library.cards.deck_serializers import card_is_sideways
from sylvan_library.cards.deck_text import parse_card_text
from sylvan_library.cards.models.card import (
    Card,
    CardFace,
    CardPrinting,
    CardLocalisation,
    CardType,
)
from sylvan_library.cards.models.decks import Deck, DeckCard
from sylvan_library.cards.models.language import Language
from sylvan_library.cards.models.rarity import Rarity
from sylvan_library.cards.models.sets import Set


def create_test_card(fields: Optional[Dict[str, Any]] = None) -> Card:
    """
    Creates a test card with fields from the given dict
    :param fields: The fields to populate
    :return: A card object
    """
    card = Card()
    card.scryfall_oracle_id = uuid.uuid4()
    card.name = uuid.uuid1()
    card.num_power = 0
    card.num_toughness = 0
    card.num_loyalty = 0
    card.colour_flags = 0
    card.colour_identity_flags = 0
    card.colour_count = 0
    card.colour_identity_count = 0
    card.colour_sort_key = 0
    card.colour_weight = 0
    card.layout = "normal"
    card.is_reserved = False
    card.is_token = False
    card.mana_value = 0

    for key, value in (fields or {}).items():
        assert hasattr(card, key)
        setattr(card, key, value)

    card.full_clean()
    card.save()
    return card


def create_test_card_face(
    card: Card, fields: Optional[Dict[str, Any]] = None
) -> CardFace:
    """
    Creates a dummy card face fr testing
    :param card: The card the face belongs to
    :param fields: Any extra fields to fill out
    :return: The dummy card face
    """
    card_face = CardFace(card=card)
    card_face.name = uuid.uuid4()
    card_face.mana_value = 0
    card_face.colour_count = 0
    card_face.colour_weight = 0
    card_face.colour_sort_key = 0

    for key, value in (fields or {}).items():
        assert hasattr(card_face, key)
        setattr(card_face, key, value)

    card_face.full_clean()
    card_face.save()
    return card_face


def create_test_card_printing(
    card: Card, set_obj: Set, fields: Optional[Dict[str, Any]] = None
) -> CardPrinting:
    """
    Creates a test CardPrinting object with values set to passed fields
    :param card: The card for the printing
    :param set_obj: The set the card is in
    :param fields: Other fields
    :return: A test CardPrinting
    """
    printing = CardPrinting()
    printing.scryfall_id = uuid.uuid4()
    printing.card = card
    printing.set = set_obj
    printing.rarity = create_test_rarity("Common", "C")
    printing.is_starter = False
    printing.is_timeshifted = fields.get("is_timeshifted", False) if fields else False
    printing.json_id = uuid.uuid4()

    if fields:
        for key, value in fields.items():
            printing.__dict__[key] = value

    printing.save()
    return printing


def create_test_language(name: str, code: str) -> Language:
    """
    Creates a test Language object
    :param name: The name of the language
    :param code: The language code
    :return:
    """
    lang = Language(name=name, code=code)
    lang.full_clean()
    lang.save()
    return lang


def create_test_card_localisation(
    printing: CardPrinting, language: Language
) -> CardLocalisation:
    """
    Creates a dummy CardLocalisation object
    :param printing: The printing to use
    :param language: The language to use
    :return:
    """
    print_lang = CardLocalisation()
    print_lang.card_printing = printing
    print_lang.language = language
    print_lang.card_name = printing.card.name
    print_lang.full_clean()
    print_lang.save()
    return print_lang


def create_test_set(name: str, setcode: str, fields: Dict[str, Any]) -> Set:
    """
    Creates a test Set with the input values
    :param name: The name of the set
    :param setcode: The code of the set
    :param fields: Other fields
    :return: A set object
    """
    set_obj, _ = Set.objects.get_or_create(name=name, code=setcode, total_set_size=0)

    for key, value in fields.items():
        set_obj.__dict__[key] = value

    set_obj.save()

    return set_obj


def create_test_rarity(name: str, symbol: str) -> Rarity:
    """
    Creates a test rarity with the given values
    :param name: The name of the rarity
    :param symbol: The rarity symbl
    :return: The dummy rarity object
    """
    rarity, _ = Rarity.objects.get_or_create(name=name, symbol=symbol, display_order=1)
    return rarity


def create_test_user() -> get_user_model():
    """
    Creates a test user
    """
    user = get_user_model()(username="testuser", password="password")
    user.full_clean()
    user.save()
    return user


class CardOwnershipTestCase(TestCase):
    """
    Test cases for card ownership
    """

    def setUp(self) -> None:
        """
        Sets up the for the unit tests
        """
        self.user = create_test_user()
        card = create_test_card({"name": "Bionic Beaver"})
        set_obj = create_test_set("Setty", "SET", {})
        printing = create_test_card_printing(card, set_obj, {})
        lang = create_test_language("English", "en")
        self.localisation = create_test_card_localisation(printing, lang)

    def test_add_card(self) -> None:
        """
        Tests that adding a card works
        """
        self.localisation.apply_user_change(5, self.user)
        ownership = self.localisation.ownerships.get(owner=self.user)
        self.assertEqual(ownership.count, 5)

    def test_subtract_card(self) -> None:
        """
        Tests that adding a card and then subtracting from it works
        """
        self.localisation.apply_user_change(3, self.user)
        ownership = self.localisation.ownerships.get(owner=self.user)
        self.assertEqual(ownership.count, 3)
        self.localisation.apply_user_change(-2, self.user)
        ownership = self.localisation.ownerships.get(owner=self.user)
        self.assertEqual(ownership.count, 1)

    def test_remove_card(self) -> None:
        """
        Tests that a card is removed if it is added and then subtracted from entirely
        """
        self.localisation.apply_user_change(3, self.user)
        ownership = self.localisation.ownerships.get(owner=self.user)
        self.assertEqual(ownership.count, 3)
        self.localisation.apply_user_change(-3, self.user)
        self.assertFalse(self.localisation.ownerships.filter(owner=self.user).exists())

    def test_overremove_card(self) -> None:
        """
        Tests that a card is removed correctly if is added and then has a subtraction greater
        than the number that was added
        """
        self.localisation.apply_user_change(3, self.user)
        ownership = self.localisation.ownerships.get(owner=self.user)
        self.assertEqual(ownership.count, 3)
        self.localisation.apply_user_change(-10, self.user)
        self.assertFalse(self.localisation.ownerships.filter(owner=self.user).exists())

    def test_proxy_kept_separate(self) -> None:
        """
        Tests that proxy and real copies of the same card are counted separately
        """
        self.localisation.apply_user_change(2, self.user)
        self.localisation.apply_user_change(3, self.user, is_proxy=True)
        real = self.localisation.ownerships.get(owner=self.user, is_proxy=False)
        proxy = self.localisation.ownerships.get(owner=self.user, is_proxy=True)
        self.assertEqual(real.count, 2)
        self.assertEqual(proxy.count, 3)

        # Removing proxies leaves the real copies alone
        self.localisation.apply_user_change(-3, self.user, is_proxy=True)
        self.assertFalse(
            self.localisation.ownerships.filter(owner=self.user, is_proxy=True).exists()
        )
        real = self.localisation.ownerships.get(owner=self.user, is_proxy=False)
        self.assertEqual(real.count, 2)

    def change_ownership(
        self, data: Dict[str, Any], request_format: Optional[str] = None
    ):
        client = APIClient()
        client.force_authenticate(self.user)
        return client.post("/api/cards/ownership-changes/", data, format=request_format)

    def test_api_adds_proxy(self) -> None:
        """
        Tests that the ownership endpoint adds a proxy when asked to
        """
        response = self.change_ownership(
            {"count": 2, "localisation": self.localisation.id, "isProxy": True},
            request_format="json",
        )
        self.assertEqual(response.status_code, 200)
        ownership = self.localisation.ownerships.get(owner=self.user)
        self.assertTrue(ownership.is_proxy)

    def test_api_form_false_is_real(self) -> None:
        """
        Tests that a form-encoded "false" adds a real card rather than a proxy
        """
        response = self.change_ownership(
            {"count": 2, "localisation": self.localisation.id, "isProxy": "false"}
        )
        self.assertEqual(response.status_code, 200)
        ownership = self.localisation.ownerships.get(owner=self.user)
        self.assertFalse(ownership.is_proxy)

    def test_api_rejects_bad_is_proxy(self) -> None:
        """
        Tests that an isProxy that isn't a boolean is refused
        """
        response = self.change_ownership(
            {"count": 2, "localisation": self.localisation.id, "isProxy": "maybe"}
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(self.localisation.ownerships.exists())


class DeckListTestCase(TestCase):
    """
    Tests for searching the deck list API
    """

    @classmethod
    def setUpTestData(cls) -> None:
        cls.user = create_test_user()
        bolt = create_test_card({"name": "Lightning Bolt"})
        elves = create_test_card({"name": "Llanowar Elves"})

        def make_deck(name: str, year: int, deck_format: str, **fields) -> Deck:
            return Deck.objects.create(
                owner=cls.user,
                name=name,
                format=deck_format,
                date_created=datetime.date(year, 1, 1),
                **fields,
            )

        burn = make_deck("Burn", 2010, "modern", subtitle="Fast red aggro")
        DeckCard.objects.create(deck=burn, card=bolt, count=4)
        elf_deck = make_deck("Elves", 2015, "standard", description="All the elves")
        DeckCard.objects.create(deck=elf_deck, card=elves, count=4)
        make_deck("Gruul idea", 2020, "standard", is_prototype=True)

        other_user = get_user_model().objects.create(username="someone else")
        Deck.objects.create(
            owner=other_user,
            name="Someone else's burn",
            format="modern",
            date_created=datetime.date(2010, 1, 1),
        )

    def deck_names(self, **params) -> List[str]:
        client = APIClient()
        client.force_authenticate(self.user)
        response = client.get("/api/cards/deck/", params)
        self.assertEqual(response.status_code, 200)
        return [deck["name"] for deck in response.json()["results"]]

    def test_newest_first_without_prototypes(self) -> None:
        self.assertEqual(self.deck_names(), ["Elves", "Burn"])

    def test_prototypes(self) -> None:
        self.assertEqual(
            self.deck_names(prototypes="include"), ["Gruul idea", "Elves", "Burn"]
        )
        self.assertEqual(self.deck_names(prototypes="only"), ["Gruul idea"])

    def test_text(self) -> None:
        self.assertEqual(self.deck_names(q="burn"), ["Burn"])
        self.assertEqual(self.deck_names(q="aggro"), ["Burn"])
        self.assertEqual(self.deck_names(q="all the"), ["Elves"])

    def test_card(self) -> None:
        self.assertEqual(self.deck_names(card="bolt"), ["Burn"])

    def test_exact_card_name(self) -> None:
        self.assertEqual(self.deck_names(card="!bolt"), [])
        self.assertEqual(self.deck_names(card="!lightning bolt"), ["Burn"])

    def test_format(self) -> None:
        self.assertEqual(self.deck_names(deck_format="standard"), ["Elves"])

    def test_years(self) -> None:
        self.assertEqual(self.deck_names(year_from="2012"), ["Elves"])
        self.assertEqual(self.deck_names(year_to="2012"), ["Burn"])
        self.assertEqual(
            self.deck_names(year_from="2010", year_to="2015"), ["Elves", "Burn"]
        )

    def test_sort(self) -> None:
        self.assertEqual(self.deck_names(sort="oldest"), ["Burn", "Elves"])
        self.assertEqual(
            self.deck_names(sort="name", prototypes="include"),
            ["Burn", "Elves", "Gruul idea"],
        )

    def test_formats(self) -> None:
        client = APIClient()
        client.force_authenticate(self.user)
        self.assertEqual(
            client.get("/api/cards/deck/formats/").json(),
            [
                {"value": "standard", "label": "Standard", "count": 2},
                {"value": "modern", "label": "Modern", "count": 1},
            ],
        )


class DeckCheckTestCase(TestCase):
    """
    Tests for checking a deck's card text while it's being edited
    """

    @classmethod
    def setUpTestData(cls) -> None:
        cls.user = create_test_user()
        create_test_card({"name": "Lightning Bolt"})
        create_test_card({"name": "Llanowar Elves"})

    def check(self, boards: Dict[str, str], deck_format: str = "") -> dict:
        client = APIClient()
        client.force_authenticate(self.user)
        response = client.post(
            "/api/cards/deck/check/",
            {"boards": boards, "format": deck_format},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        return response.json()

    def test_counts_and_issues(self) -> None:
        result = self.check(
            {
                "main": "Creatures\n4x Llanowar Elves\n\n3 lightning bolt\n2x Lightnig Bolt",
                "side": "1 bolt",
            }
        )
        self.assertEqual(result["boards"]["main"]["count"], 7)
        self.assertEqual(
            result["boards"]["main"]["issues"],
            [{"line": 5, "error": 'Unknown card "Lightnig Bolt"'}],
        )
        self.assertEqual(result["boards"]["side"]["count"], 1)
        self.assertEqual(
            result["boards"]["side"]["issues"],
            [{"line": 1, "matched": "Lightning Bolt"}],
        )
        self.assertEqual(result["boards"]["maybe"], {"count": 0, "issues": []})
        self.assertEqual(result["format_errors"], [])

    def test_names_starting_with_x(self) -> None:
        self.assertEqual(
            parse_card_text("1 Xira Arien *CMDR*"),
            (1, "Xira Arien", {"is_commander": True}),
        )
        self.assertEqual(
            parse_card_text("4x Lightning Bolt"),
            (4, "Lightning Bolt", {"is_commander": False}),
        )
        self.assertEqual(
            parse_card_text("4 x Lightning Bolt"),
            (4, "Lightning Bolt", {"is_commander": False}),
        )

    def test_format_errors(self) -> None:
        result = self.check({"main": "8 Lightning Bolt"}, "modern")
        self.assertEqual(
            result["format_errors"],
            ["You have over 4 of the following cards: Lightning Bolt"],
        )

    def test_nothing_saved(self) -> None:
        self.check({"main": "60 Lightning Bolt"}, "modern")
        self.assertFalse(Deck.objects.exists())
        self.assertFalse(DeckCard.objects.exists())

    def test_save_errors_name_the_line(self) -> None:
        client = APIClient()
        client.force_authenticate(self.user)
        response = client.post(
            "/api/cards/deck/",
            {
                "name": "Burn",
                "format": "casual",
                "date_created": "2026-01-01",
                "boards": {"main": "4 Lightning Bolt", "side": "\n1 Shock"},
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.json()["cards"], ['Side line 2: Unknown card "Shock"']
        )


class DeckCardChangeTestCase(TestCase):
    """
    Tests for adding cards to a deck one at a time, as from the search page
    """

    @classmethod
    def setUpTestData(cls) -> None:
        cls.user = create_test_user()
        cls.bolt = create_test_card({"name": "Lightning Bolt"})
        cls.token = create_test_card({"name": "Goblin", "is_token": True})
        cls.deck = Deck.objects.create(
            owner=cls.user,
            name="Burn",
            format="modern",
            date_created=datetime.date(2020, 1, 1),
            is_prototype=True,
        )

    def change(self, card: Card, board: str, change: int, user=None):
        client = APIClient()
        client.force_authenticate(user or self.user)
        return client.post(
            f"/api/cards/deck/{self.deck.id}/cards/",
            {"card": card.id, "board": board, "change": change},
            format="json",
        )

    def test_add_and_remove(self) -> None:
        self.change(self.bolt, "main", 1)
        response = self.change(self.bolt, "main", 2)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["cards"], {str(self.bolt.id): {"main": 3}})
        self.assertEqual(response.json()["board_counts"]["main"], 3)

        self.change(self.bolt, "side", 1)
        response = self.change(self.bolt, "main", -3)
        self.assertEqual(response.json()["cards"], {str(self.bolt.id): {"side": 1}})
        self.assertFalse(self.deck.cards.filter(board="main").exists())

    def test_remove_missing_card(self) -> None:
        response = self.change(self.bolt, "main", -1)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["cards"], {})

    def test_tokens_not_allowed(self) -> None:
        response = self.change(self.token, "main", 1)
        self.assertEqual(response.status_code, 400)
        self.assertFalse(self.deck.cards.exists())

    def test_other_users_deck(self) -> None:
        other_user = get_user_model().objects.create(username="someone else")
        self.assertEqual(self.change(self.bolt, "main", 1, other_user).status_code, 404)
        self.assertFalse(self.deck.cards.exists())

    def test_card_counts(self) -> None:
        self.change(self.bolt, "main", 4)
        client = APIClient()
        client.force_authenticate(self.user)
        response = client.get(f"/api/cards/deck/{self.deck.id}/card-counts/")
        self.assertEqual(
            response.json(),
            {
                "id": self.deck.id,
                "name": "Burn",
                "is_prototype": True,
                "board_counts": {"main": 4, "side": 0, "maybe": 0, "acquire": 0},
                "cards": {str(self.bolt.id): {"main": 4}},
            },
        )


class CardIsSidewaysTestCase(TestCase):
    """
    Tests for which cards are printed sideways
    """

    def test_layouts(self) -> None:
        for layout, sideways in (
            ("normal", False),
            ("split", True),
            ("planar", True),
            ("aftermath", False),
            ("flip", False),
        ):
            card = create_test_card({"layout": layout})
            create_test_card_face(card, {"side": "a"})
            self.assertEqual(card_is_sideways(card), sideways, layout)

    def test_battle_front(self) -> None:
        battle = CardType.objects.create(name="Battle")
        creature = CardType.objects.create(name="Creature")
        card = create_test_card({"layout": "transform"})
        create_test_card_face(card, {"side": "a"}).types.add(battle)
        create_test_card_face(card, {"side": "b"}).types.add(creature)
        self.assertTrue(card_is_sideways(card))

        werewolf = create_test_card({"layout": "transform"})
        create_test_card_face(werewolf, {"side": "a"}).types.add(creature)
        create_test_card_face(werewolf, {"side": "b"}).types.add(creature)
        self.assertFalse(card_is_sideways(werewolf))
