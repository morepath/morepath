"""Static types for the directives on :class:`morepath.App`.

This stub only exists for type checkers. At runtime the directives are
created by :func:`dectate.directive`, see :mod:`morepath.app`.

Type checkers never infer the types of unannotated parameters from a
decorator. What these declarations do is *check* the annotations of a
decorated function against the arguments Morepath passes to it.

The decorated function keeps its return type, but its parameters become
``...``. Returning the expected signature instead would reject valid
stacked directives, and type checkers cannot both check a signature and
return it unchanged.

The parameters of each ``__call__`` have to match the ``__init__`` of the
corresponding action in :mod:`morepath.directive`.
"""

from collections.abc import Callable, Collection
from types import TracebackType
from typing import Any, Concatenate, Generic, ParamSpec, TypeVar, overload

from webob.response import Response as BaseResponse

from dectate.config import Action, Composite, DirectiveAbbreviation
from reg import KeyIndex
from reg.types import DispatchCall, DispatchMethodCall

from .app import App
from .authentication import Identity, NoIdentity
from .converter import Converter
from .request import Request
from .settings import SettingRegistry
from .types import Render, StrPath, SupportsItems

_P = ParamSpec("_P")
_Q = ParamSpec("_Q")
_R = TypeVar("_R")
_Ret = TypeVar("_Ret")
_C = TypeVar("_C", bound=type[Any])
_AppT = TypeVar("_AppT", bound=App)
_OwnerT = TypeVar("_OwnerT", bound=App)
_MountedT = TypeVar("_MountedT", bound=App)
_M = TypeVar("_M")
_L = TypeVar("_L")
_I = TypeVar("_I")
_Perm = TypeVar("_Perm")

# NOTE: Model classes are typed as ``Callable[..., _M]`` instead of
#       ``type[_M]``, because mypy rejects abstract classes and protocols
#       for the latter (``type-abstract``).

class _With:
    def __enter__(self) -> DirectiveAbbreviation: ...
    def __exit__(
        self,
        type: type[BaseException] | None,
        value: BaseException | None,
        tb: TracebackType | None,
    ) -> None: ...

class _Takes(_With, Generic[_P]):
    """Checks the parameters of the decorated function."""

    def __call__(self, wrapped: Callable[_P, _R], /) -> Callable[..., _R]: ...

class _Returns(_With, Generic[_P, _Ret]):
    """Checks parameters and return type of the decorated function."""

    def __call__(self, wrapped: Callable[_P, _Ret], /) -> Callable[..., _Ret]: ...

class _OptionalApp(_With, Generic[_P, _Q, _Ret]):
    """For functions that may take ``app`` as their first argument."""

    @overload
    def __call__(self, wrapped: Callable[_P, _Ret], /) -> Callable[..., _Ret]: ...
    @overload
    def __call__(self, wrapped: Callable[_Q, _Ret], /) -> Callable[..., _Ret]: ...

class _ClassOnly(_With):
    def __call__(self, wrapped: _C, /) -> _C: ...

class _Directive(Generic[_AppT]):
    __name__: str
    __qualname__: str
    action_factory: type[Action | Composite]
    def partial(self, *args: Any, **kw: Any) -> DirectiveAbbreviation: ...

class SettingDirective(_Directive[_AppT]):
    def __get__(
        self, instance: object, owner: type[_OwnerT], /
    ) -> SettingDirective[_OwnerT]: ...
    def __call__(
        self,
        section: str,
        name: str,
    ) -> _Takes[[]]: ...

class SettingSectionDirective(_Directive[_AppT]):
    def __get__(
        self, instance: object, owner: type[_OwnerT], /
    ) -> SettingSectionDirective[_OwnerT]: ...
    def __call__(
        self,
        section: str,
    ) -> _Returns[[], SupportsItems[str, Any]]: ...

class PredicateFallbackDirective(_Directive[_AppT]):
    def __get__(
        self, instance: object, owner: type[_OwnerT], /
    ) -> PredicateFallbackDirective[_OwnerT]: ...
    def __call__(
        self,
        dispatch: DispatchCall[..., Any],
        func: Callable[..., Any],
    ) -> _Takes[...]: ...

class PredicateDirective(_Directive[_AppT]):
    def __get__(
        self, instance: object, owner: type[_OwnerT], /
    ) -> PredicateDirective[_OwnerT]: ...
    def __call__(
        self,
        dispatch: DispatchCall[..., Any],
        name: str,
        default: Any,
        index: type[KeyIndex],
        before: Callable[..., Any] | None = None,
        after: Callable[..., Any] | None = None,
    ) -> _Takes[...]: ...

class MethodDirective(_Directive[_AppT]):
    def __get__(
        self, instance: object, owner: type[_OwnerT], /
    ) -> MethodDirective[_OwnerT]: ...
    def __call__(
        self,
        dispatch_method: DispatchMethodCall[_P, Any, Any],
        **kw: Any,
    ) -> _Takes[Concatenate[_AppT, _P]]: ...

class ConverterDirective(_Directive[_AppT]):
    def __get__(
        self, instance: object, owner: type[_OwnerT], /
    ) -> ConverterDirective[_OwnerT]: ...
    def __call__(
        self,
        type: Callable[..., Any],
    ) -> _Returns[[], Converter[Any]]: ...

class PathDirective(_Directive[_AppT]):
    def __get__(
        self, instance: object, owner: type[_OwnerT], /
    ) -> PathDirective[_OwnerT]: ...
    @overload
    def __call__(
        self,
        path: str,
        model: None = None,
        variables: Callable[[Any], dict[str, Any]]
        | Callable[[_AppT, Any], dict[str, Any]]
        | None = None,
        converters: dict[str, Any] | None = None,
        required: Collection[str] | None = None,
        get_converters: Callable[[], dict[str, Any]] | None = None,
        absorb: bool = False,
    ) -> _ClassOnly: ...
    @overload
    def __call__(
        self,
        path: str,
        model: Callable[..., _M],
        variables: Callable[[_M], dict[str, Any]]
        | Callable[[_AppT, _M], dict[str, Any]]
        | None = None,
        converters: dict[str, Any] | None = None,
        required: Collection[str] | None = None,
        get_converters: Callable[[], dict[str, Any]] | None = None,
        absorb: bool = False,
    ) -> _Returns[..., _M | None]: ...

class PermissionRuleDirective(_Directive[_AppT]):
    def __get__(
        self, instance: object, owner: type[_OwnerT], /
    ) -> PermissionRuleDirective[_OwnerT]: ...
    @overload
    def __call__(
        self,
        model: Callable[..., _M],
        permission: Callable[..., _Perm],
    ) -> _OptionalApp[
        [Identity, _M, type[_Perm]],
        [_AppT, Identity, _M, type[_Perm]],
        bool,
    ]: ...
    @overload
    def __call__(
        self,
        model: Callable[..., _M],
        permission: Callable[..., _Perm],
        identity: None,
    ) -> _OptionalApp[
        [NoIdentity, _M, type[_Perm]],
        [_AppT, NoIdentity, _M, type[_Perm]],
        bool,
    ]: ...
    @overload
    def __call__(
        self,
        model: Callable[..., _M],
        permission: Callable[..., _Perm],
        identity: Callable[..., _I],
    ) -> _OptionalApp[
        [_I, _M, type[_Perm]],
        [_AppT, _I, _M, type[_Perm]],
        bool,
    ]: ...

class TemplateDirectoryDirective(_Directive[_AppT]):
    def __get__(
        self, instance: object, owner: type[_OwnerT], /
    ) -> TemplateDirectoryDirective[_OwnerT]: ...
    def __call__(
        self,
        after: Callable[[], StrPath] | None = None,
        before: Callable[[], StrPath] | None = None,
        name: str | None = None,
    ) -> _Returns[[], StrPath]: ...

class TemplateLoaderDirective(_Directive[_AppT]):
    def __get__(
        self, instance: object, owner: type[_OwnerT], /
    ) -> TemplateLoaderDirective[_OwnerT]: ...
    def __call__(
        self,
        extension: str,
    ) -> _Takes[[list[Any], SettingRegistry]]: ...

class TemplateRenderDirective(_Directive[_AppT]):
    def __get__(
        self, instance: object, owner: type[_OwnerT], /
    ) -> TemplateRenderDirective[_OwnerT]: ...
    def __call__(
        self,
        extension: str,
    ) -> _Returns[[Any, str, Render], Render]: ...

class ViewDirective(_Directive[_AppT]):
    def __get__(
        self, instance: object, owner: type[_OwnerT], /
    ) -> ViewDirective[_OwnerT]: ...
    @overload
    def __call__(
        self,
        model: Callable[..., _M],
        render: Callable[[Any, Any], BaseResponse] | None = None,
        template: str | None = None,
        load: None = None,
        permission: object | None = None,
        internal: bool = False,
        **predicates: Any,
    ) -> _Takes[[_M, Request[_AppT]]]: ...
    @overload
    def __call__(
        self,
        model: Callable[..., _M],
        render: Callable[[Any, Any], BaseResponse] | None = None,
        template: str | None = None,
        *,
        load: Callable[[Any], _L],
        permission: object | None = None,
        internal: bool = False,
        **predicates: Any,
    ) -> _Takes[[_M, Request[_AppT], _L]]: ...
    @overload
    def __call__(
        self,
        model: Callable[..., _M],
        render: Callable[[Any, Any], BaseResponse] | None,
        template: str | None,
        load: Callable[[Any], _L],
        permission: object | None = None,
        internal: bool = False,
        **predicates: Any,
    ) -> _Takes[[_M, Request[_AppT], _L]]: ...

class MountDirective(_Directive[_AppT]):
    def __get__(
        self, instance: object, owner: type[_OwnerT], /
    ) -> MountDirective[_OwnerT]: ...
    def __call__(
        self,
        path: str,
        app: type[_MountedT],
        variables: Callable[[_MountedT], dict[str, Any]] | None = None,
        converters: dict[str, Any] | None = None,
        required: Collection[str] | None = None,
        get_converters: Callable[[], dict[str, Any]] | None = None,
        name: str | None = None,
    ) -> _Returns[..., App | None]: ...

class DeferLinksDirective(_Directive[_AppT]):
    def __get__(
        self, instance: object, owner: type[_OwnerT], /
    ) -> DeferLinksDirective[_OwnerT]: ...
    def __call__(
        self,
        model: Callable[..., _M],
    ) -> _Returns[[_AppT, _M], App | None]: ...

class DeferClassLinksDirective(_Directive[_AppT]):
    def __get__(
        self, instance: object, owner: type[_OwnerT], /
    ) -> DeferClassLinksDirective[_OwnerT]: ...
    def __call__(
        self,
        model: Callable[..., _M],
        variables: Callable[[_M], dict[str, Any]],
    ) -> _Returns[[_AppT, type[_M], dict[str, Any]], App | None]: ...

class TweenFactoryDirective(_Directive[_AppT]):
    def __get__(
        self, instance: object, owner: type[_OwnerT], /
    ) -> TweenFactoryDirective[_OwnerT]: ...
    def __call__(
        self,
        under: Callable[..., Any] | None = None,
        over: Callable[..., Any] | None = None,
        name: str | None = None,
    ) -> _Returns[
        [_AppT, Callable[[Any], Any]], Callable[[Request[_AppT]], BaseResponse]
    ]: ...

class IdentityPolicyDirective(_Directive[_AppT]):
    def __get__(
        self, instance: object, owner: type[_OwnerT], /
    ) -> IdentityPolicyDirective[_OwnerT]: ...
    def __call__(
        self,
    ) -> _OptionalApp[[], [SettingRegistry], Any]: ...

class VerifyIdentityDirective(_Directive[_AppT]):
    def __get__(
        self, instance: object, owner: type[_OwnerT], /
    ) -> VerifyIdentityDirective[_OwnerT]: ...
    @overload
    def __call__(
        self,
    ) -> _OptionalApp[[Identity], [_AppT, Identity], bool]: ...
    @overload
    def __call__(
        self,
        identity: Callable[..., _I],
    ) -> _OptionalApp[[_I], [_AppT, _I], bool]: ...

class DumpJsonDirective(_Directive[_AppT]):
    def __get__(
        self, instance: object, owner: type[_OwnerT], /
    ) -> DumpJsonDirective[_OwnerT]: ...
    @overload
    def __call__(
        self,
    ) -> _OptionalApp[
        [object, Request[_AppT]], [_AppT, object, Request[_AppT]], Any
    ]: ...
    @overload
    def __call__(
        self,
        model: Callable[..., _M],
    ) -> _OptionalApp[[_M, Request[_AppT]], [_AppT, _M, Request[_AppT]], Any]: ...

class LinkPrefixDirective(_Directive[_AppT]):
    def __get__(
        self, instance: object, owner: type[_OwnerT], /
    ) -> LinkPrefixDirective[_OwnerT]: ...
    def __call__(
        self,
    ) -> _OptionalApp[[Request[_AppT]], [_AppT, Request[_AppT]], str]: ...
