``pipx run`` under the uv backend now refuses a direct reference without a URL scheme, such as ``demo@main`` or
``--with dep@1.0``, as ``pipx install`` and the pip backend do. uv read ``main`` as the path ``./main``, then built
and ran that directory from the working directory.
