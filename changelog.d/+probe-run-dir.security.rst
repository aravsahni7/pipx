pipx now asks a candidate interpreter for its version from the pipx home rather than the working directory, so a
version manager's shim no longer picks the Python it starts from a ``.tool-versions`` or similar file there.
