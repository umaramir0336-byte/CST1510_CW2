"""
dialogue.py - one travel-booking conversation from the Microsoft Frames data set.

A conversation arrives as a big nested dictionary (turns -> labels -> acts -> args).
The Dialogue class hides that nesting: the rest of the app asks simple questions
such as dialogue.budget() or dialogue.booked() and gets back clean values.
"""

import re

# Words people typed instead of numbers ("two adults", "just me").
NUMBER_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
    "eight": 8, "nine": 9, "ten": 10, "alone": 1, "me": 1, "just me": 1,
    "myself": 1, "solo": 1, "couple": 2,
}

NUMBER_PATTERN = re.compile(r"\d+(?:\.\d+)?")     # 1700, 2816.73


def parse_number(text):
    """Pull the first number out of messy text. Returns a float, or None if there is none.

    "1700"      -> 1700.0
    "$2,816.73" -> 2816.73
    "two"       -> 2.0
    "-1"        -> None   (the data set uses -1 for "no value given")
    "cheaper"   -> None
    """
    if text is None:
        return None
    text = str(text).strip().lower()
    if text in ("", "-1", "none", "nan"):
        return None
    if text in NUMBER_WORDS:
        return float(NUMBER_WORDS[text])
    match = NUMBER_PATTERN.search(text.replace(",", ""))
    if match is None:
        return None
    return float(match.group())


class Dialogue:
    """One conversation between a customer ('user') and a travel agent ('wizard')."""

    def __init__(self, raw):
        """Store the parts of the raw dictionary we need. Bad input raises ValueError."""
        if not isinstance(raw, dict) or "id" not in raw or not raw.get("turns"):
            raise ValueError("A dialogue needs an 'id' and at least one turn.")
        self.dialogue_id = raw["id"]
        self.user_id = raw.get("user_id", "")
        self.wizard_id = raw.get("wizard_id", "")
        self.turns = raw["turns"]
        labels = raw.get("labels") or {}
        self.user_rating = labels.get("userSurveyRating")
        self.task_success = labels.get("wizardSurveyTaskSuccessful")

    # ---- small helpers -------------------------------------------------------

    def turns_by(self, author):
        """Only the turns written by 'user' or by 'wizard'."""
        return [turn for turn in self.turns if turn.get("author") == author]

    def acts_by(self, author):
        """Every dialogue act (inform, offer, request ...) written by one side."""
        acts = []
        for turn in self.turns_by(author):
            acts.extend(turn.get("labels", {}).get("acts", []))
        return acts

    def count_acts(self, author, name):
        """How many times one side used an act, e.g. count_acts('wizard', 'offer')."""
        return sum(1 for act in self.acts_by(author) if act.get("name") == name)

    def first_value(self, key):
        """The first value the customer gave for a slot such as 'dst_city' or 'budget'.

        The annotators stored the customer's wishes in 'frames'. We read the user's
        turns in order and return the first value that was not negated.
        """
        for turn in self.turns_by("user"):
            for frame in turn.get("labels", {}).get("frames", []):
                for item in frame.get("info", {}).get(key, []):
                    if not item.get("negated") and item.get("val") not in (None, "", "-1"):
                        return item["val"]
        return None

    # ---- the facts the app uses ------------------------------------------------

    def budget(self):
        return parse_number(self.first_value("budget"))

    def n_adults(self):
        number = parse_number(self.first_value("n_adults"))
        return int(number) if number else None

    def booked(self):
        """True if the agent made a booking (an act with action = book)."""
        for act in self.acts_by("wizard"):
            for arg in act.get("args", []):
                if arg.get("key") == "action" and arg.get("val") == "book":
                    return True
        return False

    def last_offer_price(self):
        """The price of the last package the agent offered, or None."""
        price = None
        for act in self.acts_by("wizard"):
            for arg in act.get("args", []):
                if arg.get("key") == "price":
                    number = parse_number(arg.get("val"))
                    if number is not None:
                        price = number
        return price

    def n_frames(self):
        """How many different trips the customer explored (frames) during the chat."""
        ids = set()
        for turn in self.turns:
            for frame in turn.get("labels", {}).get("frames", []):
                ids.add(frame.get("frame_id"))
        return max(len(ids), 1)

    def duration_minutes(self):
        """Minutes from the first message to the last one."""
        times = [turn["timestamp"] for turn in self.turns if turn.get("timestamp") is not None]
        if len(times) < 2:
            return None
        return round((max(times) - min(times)) / 60000, 1)

    def to_row(self):
        """Everything above as one flat dictionary: one row of the final table."""
        return {
            "dialogue_id": self.dialogue_id,
            "origin": self.first_value("or_city"),
            "destination": self.first_value("dst_city"),
            "start_date": self.first_value("str_date"),
            "budget": self.budget(),
            "n_adults": self.n_adults(),
            "n_turns": len(self.turns),
            "n_frames": self.n_frames(),
            "n_offers": self.count_acts("wizard", "offer"),
            "n_no_result": self.count_acts("wizard", "no_result"),
            "booked": int(self.booked()),
            "last_offer_price": self.last_offer_price(),
            "duration_min": self.duration_minutes(),
            "user_rating": self.user_rating,
            "task_success": None if self.task_success is None else int(self.task_success),
        }

    def __repr__(self):
        return f"Dialogue({self.dialogue_id[:8]}..., {len(self.turns)} turns)"
