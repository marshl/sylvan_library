"""
Miscellaneous card parameters (mostly the "is" and "has" parameters)
"""

from typing import List

from django.db.models import Q

from sylvan_library.cardsearch.parameters.base_parameters import (
    CardSearchNumericalParameter,
    ParameterArgs,
    QueryContext,
    CardSearchParameter,
    CardSearchBinaryParameter,
)


class CardLayoutParameter(CardSearchParameter):
    """
    Parameter for whether a card has any phyrexian mana symbols or not
    """

    @classmethod
    def get_parameter_name(cls) -> str:
        return "layout"

    @classmethod
    def get_search_operators(cls) -> List[str]:
        return [":", "="]

    @classmethod
    def get_search_keywords(cls) -> List[str]:
        return ["layout", "l"]

    def query(self, query_context: QueryContext) -> Q:
        return Q(card__layout=self.value, _negated=self.negated)

    def get_pretty_str(self, query_context: QueryContext) -> str:
        return f"card layout " + ("isn't" if self.negated else "is") + f" {self.value}"


class CardIsPhyrexianParam(CardSearchBinaryParameter):
    """
    Parameter for whether a card has any phyrexian mana symbols or not
    """

    @classmethod
    def get_is_keywords(cls) -> str:
        return "phyrexian"

    @classmethod
    def get_parameter_name(cls) -> str:
        return "is phyrexian"

    def query(self, query_context: QueryContext) -> Q:
        query = Q(card__faces__mana_cost__icontains="/p") | Q(
            card__faces__rules_text__icontains="/p"
        )
        return ~query if self.negated else query

    def get_pretty_str(self, query_context: QueryContext) -> str:
        return (
            "the cards "
            + ("don't have" if self.negated else "have")
            + " Phyrexian mana"
        )


class CardHasWatermarkParam(CardSearchBinaryParameter):
    """
    Parameter for whether a printing has a watermark or not
    """

    @classmethod
    def get_parameter_name(cls) -> str:
        return "has watermark"

    @classmethod
    def get_is_keywords(cls) -> str:
        return "watermark"

    def query(self, query_context: QueryContext) -> Q:
        return Q(face_printings__watermark__isnull=self.negated)

    def get_pretty_str(self, query_context: QueryContext) -> str:
        return (
            "the cards " + ("don't have " if self.negated else "have") + " a watermark"
        )


class CardIsReprintParam(CardSearchBinaryParameter):
    """
    Parameter for whether a printing has been printed before (is:reprint), or is the
    card's first printing (is:new)
    """

    @classmethod
    def get_is_keywords(cls) -> List[str]:
        return ["reprint", "new"]

    @classmethod
    def get_parameter_name(cls) -> str:
        return "reprint"

    def __init__(self, param_args: ParameterArgs, negated: bool = False):
        super().__init__(param_args, negated)
        # A new printing is one that isn't a reprint
        if param_args.value.lower() == "new":
            self.negated = not self.negated

    def query(self, query_context: QueryContext) -> Q:
        return Q(is_reprint=True, _negated=self.negated)

    def get_pretty_str(self, query_context: QueryContext) -> str:
        return "the cards " + ("aren't" if self.negated else "are") + " reprints"


class CardHasColourIndicatorParam(CardSearchBinaryParameter):
    """
    Parameter for whether a card has a colour indicator or not
    """

    @classmethod
    def get_is_keywords(cls) -> str:
        return "indicator"

    @classmethod
    def get_parameter_name(cls) -> str:
        return "colour indicator"

    def query(self, query_context: QueryContext) -> Q:

        query = Q(card__faces__colour_indicator=0)
        return query if self.negated else ~query

    def get_pretty_str(self, query_context: QueryContext) -> str:
        return (
            "the cards "
            + ("don't have" if self.negated else "have")
            + " colour indicators"
        )


class CardIsHybridParam(CardSearchBinaryParameter):
    """
    Parameter for whether a card has hybrid mana in its cost
    """

    @classmethod
    def get_is_keywords(cls) -> str:
        return "hybrid"

    @classmethod
    def get_parameter_name(cls) -> str:
        return "is hybrid"

    def query(self, query_context: QueryContext) -> Q:
        query = Q(card__faces__mana_cost__iregex=r"\/[wubrg]")
        return ~query if self.negated else query

    def get_pretty_str(self, query_context: QueryContext) -> str:
        return (
            "the cards " + ("don't have" if self.negated else "have") + " hybrid mana"
        )


class CardIsCommanderParam(CardSearchBinaryParameter):
    """
    Parameter for whether this card can be yor commander
    """

    @classmethod
    def get_is_keywords(cls) -> List[str]:
        return ["commander", "general"]

    @classmethod
    def get_parameter_name(cls) -> str:
        return "is commander"

    def query(self, query_context: QueryContext) -> Q:
        query = Q(card__search_metadata__is_commander=True)

        return ~query if self.negated else query

    def get_pretty_str(self, query_context: QueryContext) -> str:
        return (
            "the cards " + ("can't" if self.negated else "can") + " be your commander"
        )


class CardIsVanillaParam(CardSearchBinaryParameter):
    @classmethod
    def get_is_keywords(cls) -> List[str]:
        return ["vanilla"]

    @classmethod
    def get_parameter_name(cls) -> str:
        return "vanilla"

    def query(self, query_context: QueryContext) -> Q:
        query = Q(card__faces__rules_text__isnull=True) & Q(
            card__faces__types__name="Creature"
        )
        return ~query if self.negated else query

    def get_pretty_str(self, query_context: QueryContext):
        return "the cards " + ("aren't" if self.negated else "are") + " vanilla"


class CardCollectorNumberParam(CardSearchNumericalParameter):
    """
    The parameter for searching by a card's numerical power
    """

    @classmethod
    def get_parameter_name(cls) -> str:
        return "collector number"

    @classmethod
    def get_search_keywords(cls) -> List[str]:
        return ["number", "cnum", "num"]

    def query(self, query_context: QueryContext) -> Q:

        args = self.get_args("numerical_number", query_context)
        query = Q(**args)
        return ~query if self.negated else query

    def get_pretty_str(self, query_context: QueryContext) -> str:
        return f"the printing's collector number {'is not ' if self.negated else ''}{self.operator} {self.number}"
