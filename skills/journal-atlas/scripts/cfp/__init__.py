"""Calls for papers: one parser per site, one record format, one merge rule.

    fetch.py     the reader every parser uses (robots, a pause between requests, a cache)
    model.py     what a parser returns, how listings become records, the same-call rule
    match.py     which entry a call belongs to, and the names of venues that have no entry
    sources/     one module per site

The command is collect_calls.py, one folder up. The data and its description
are in data/calls-for-papers/.
"""
