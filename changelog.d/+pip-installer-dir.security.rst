The pip backend runs ``pip install`` and ``pip list --outdated`` from the pipx home instead of the environment's root,
where an installed wheel's data files could stand in for a relative path or an index URL that pip read as a path.
