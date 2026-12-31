"""One module per site. Each has NAME, ROLE, HOME and

    read(fetcher, today, details=True, known=None, report=None) -> iterator of cfp.model.Listing

and nothing else is asked of it. LABEL (the name to show) and LICENCE (name and
address, where the source publishes its data under one) go into sources.json;
AREA is the field of all its calls, where they have one in common. To add a site, write the module and list it here.
"""
from . import by_hand, ccfddl, conference_map, hci_deadlines, linguistlist, philevents, springer, upenn, venue_radar, wikicfp

SOURCES = {module.NAME: module for module in (philevents, wikicfp, upenn, linguistlist, conference_map, hci_deadlines, ccfddl, venue_radar, springer, by_hand)}
