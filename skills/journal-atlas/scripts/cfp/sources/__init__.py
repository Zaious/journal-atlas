"""One module per site. Each has NAME, ROLE, HOME and

    read(fetcher, today, details=True, known=None, report=None) -> iterator of cfp.model.Listing

and nothing else is asked of it. To add a site, write the module and list it here.
"""
from . import linguistlist, philevents, upenn, wikicfp

SOURCES = {module.NAME: module for module in (philevents, wikicfp, upenn, linguistlist)}
