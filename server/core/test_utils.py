from html.parser import HTMLParser


class _ConfirmButtons(HTMLParser):
    def __init__(self):
        super().__init__()
        self.found = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "data-confirm" in attrs:
            self.found.append(attrs)


def confirm_buttons(response):
    """Every element on the page that asks "Are you sure?" first, as a dict of its
    attributes (HTML entities already decoded, so values read as the user sees them)."""
    parser = _ConfirmButtons()
    parser.feed(response.content.decode())
    return parser.found


def confirm_button(response, title):
    """The one element whose dialog title is `title`."""
    matches = [b for b in confirm_buttons(response) if b["data-confirm"] == title]
    assert len(matches) == 1, f"{len(matches)} buttons ask {title!r}"
    return matches[0]
