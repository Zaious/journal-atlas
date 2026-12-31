"""One module per site. Each has NAME, ROLE, HOME and

    read(fetcher, today, details=True, known=None, report=None) -> iterator of cfp.model.Listing

and nothing else is asked of it. saved_lists.py makes one such object for each
publisher whose list was read by hand. LABEL (the name to show) and LICENCE (name and
address, where the source publishes its data under one) go into sources.json;
AREA is the field of all its calls, where they have one in common. To add a site, write the module and list it here.
"""
from . import by_hand, ccfddl, conference_map, hci_deadlines, linguistlist, philevents, saved_lists, springer, taylor_francis
from . import upenn, venue_radar, wikicfp

SOURCES = {module.NAME: module for module in (philevents, wikicfp, upenn, linguistlist, conference_map, hci_deadlines, ccfddl, venue_radar,
                                            springer, taylor_francis, *saved_lists.SITES, by_hand)}
