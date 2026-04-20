import typing as t

if t.TYPE_CHECKING:
    from .runtime import Undefined


class TemplateError(Exception):
    """Baseclass for all template errors."""

    def __init__(self, message: str | None = None) -> None:
        super().__init__(message)

    @property
    def message(self) -> str | None:
        return self.args[0] if self.args else None

    def to_dict(self) -> dict[str, t.Any]:
        """Return a dictionary representation of the error for structured
        error reporting and serialization.

        Subclasses override this to include additional context-specific
        fields.  The base implementation includes the error type and
        message.

        .. versionadded:: 3.2
        """
        return {
            "type": type(self).__name__,
            "message": self.message,
        }


class TemplateNotFound(IOError, LookupError, TemplateError):
    """Raised if a template does not exist.

    .. versionchanged:: 3.2
        The default string representation now includes a descriptive
        prefix when no explicit message was provided.

    .. versionchanged:: 2.11
        If the given name is :class:`Undefined` and no message was
        provided, an :exc:`UndefinedError` is raised.
    """

    # Silence the Python warning about message being deprecated since
    # it's not valid here.
    message: str | None = None

    def __init__(
        self,
        name: t.Union[str, "Undefined"] | None,
        message: str | None = None,
    ) -> None:
        IOError.__init__(self, name)

        if message is None:
            from .runtime import Undefined

            if isinstance(name, Undefined):
                name._fail_with_undefined_error()

            message = name

        self.message = message
        self.name = name
        self.templates = [name]

    def __str__(self) -> str:
        # Provide a descriptive message when no explicit message was given
        # and the auto-generated message is just the template name.
        if self.name is not None and self.message == self.name:
            return f"{self.name!r} not found"
        return str(self.message)

    def to_dict(self) -> dict[str, t.Any]:
        info = super().to_dict()
        info["name"] = self.name
        info["templates"] = list(self.templates)
        return info


class TemplatesNotFound(TemplateNotFound):
    """Like :class:`TemplateNotFound` but raised if multiple templates
    are selected.  This is a subclass of :class:`TemplateNotFound`
    exception, so just catching the base exception will catch both.

    .. versionchanged:: 2.11
        If a name in the list of names is :class:`Undefined`, a message
        about it being undefined is shown rather than the empty string.

    .. versionadded:: 2.2
    """

    def __init__(
        self,
        names: t.Sequence[t.Union[str, "Undefined"]] = (),
        message: str | None = None,
    ) -> None:
        if message is None:
            from .runtime import Undefined

            parts = []

            for name in names:
                if isinstance(name, Undefined):
                    parts.append(name._undefined_message)
                else:
                    parts.append(name)

            count = len(parts)
            parts_str = ", ".join(repr(str(p)) for p in parts)

            if count == 0:
                message = "no template names were provided"
            elif count == 1:
                message = f"the template {parts_str} was not found"
            else:
                message = (
                    f"none of the {count} templates given were"
                    f" found: {parts_str}"
                )

        super().__init__(names[-1] if names else None, message)
        self.templates = list(names)


class TemplateSyntaxError(TemplateError):
    """Raised to tell the user that there is a problem with the template."""

    def __init__(
        self,
        message: str,
        lineno: int,
        name: str | None = None,
        filename: str | None = None,
        context_lines: int = 0,
    ) -> None:
        super().__init__(message)
        self.lineno = lineno
        self.name = name
        self.filename = filename
        self.source: str | None = None
        self.context_lines = context_lines

        # this is set to True if the debug.translate_syntax_error
        # function translated the syntax error into a new traceback
        self.translated = False

    def _format_source_line(
        self, source_line: str, lineno: int, is_error: bool = False
    ) -> str:
        """Format a single source line for display in error output.

        :param source_line: The raw source line text.
        :param lineno: The line number to display.
        :param is_error: Whether this is the line that caused the error.
        """
        marker = ">>" if is_error else "  "
        return f"  {marker} {lineno}| {source_line.strip()}"

    def __str__(self) -> str:
        # for translated errors we only return the message
        if self.translated:
            return t.cast(str, self.message)

        # otherwise attach some stuff
        location = f"line {self.lineno}"
        name = self.filename or self.name
        if name:
            location = f'File "{name}", {location}'
        lines = [t.cast(str, self.message), "  at " + location]

        # if the source is set, add the line(s) to the output
        if self.source is not None:
            source_lines = self.source.splitlines()
            err_idx = self.lineno - 1

            if err_idx < 0 or err_idx >= len(source_lines):
                pass
            elif self.context_lines > 0:
                start = max(0, err_idx - self.context_lines)
                end = min(len(source_lines), err_idx + self.context_lines + 1)
                for idx in range(start, end):
                    lines.append(
                        self._format_source_line(
                            source_lines[idx], idx + 1, is_error=(idx == err_idx)
                        )
                    )
            else:
                lines.append(
                    self._format_source_line(
                        source_lines[err_idx], self.lineno, is_error=True
                    )
                )

        return "\n".join(lines)

    def __reduce__(self):  # type: ignore
        # https://bugs.python.org/issue1692335 Exceptions that take
        # multiple required arguments have problems with pickling.
        # Without this, raises TypeError: __init__() missing 1 required
        # positional argument: 'lineno'
        return self.__class__, (
            self.message,
            self.lineno,
            self.name,
            self.filename,
            self.context_lines,
        )

    def to_dict(self) -> dict[str, t.Any]:
        info = super().to_dict()
        info["lineno"] = self.lineno
        info["name"] = self.name
        info["filename"] = self.filename
        info["source"] = self.source
        return info


class TemplateAssertionError(TemplateSyntaxError):
    """Like a template syntax error, but covers cases where something in the
    template caused an error at compile time that wasn't necessarily caused
    by a syntax error.  However it's a direct subclass of
    :exc:`TemplateSyntaxError` and has the same attributes.
    """


class TemplateRuntimeError(TemplateError):
    """A generic runtime error in the template engine.  Under some situations
    Jinja may raise this exception.
    """


class UndefinedError(TemplateRuntimeError):
    """Raised if a template tries to operate on :class:`Undefined`."""


class SecurityError(TemplateRuntimeError):
    """Raised if a template tries to do something insecure if the
    sandbox is enabled.
    """


class FilterArgumentError(TemplateRuntimeError):
    """This error is raised if a filter was called with inappropriate
    arguments
    """
