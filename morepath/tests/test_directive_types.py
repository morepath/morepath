"""Tests for the static types of the directives.

The ``type: ignore`` comments mark mistakes that have to be reported.
Both checkers are set up to report unused ignore comments, so these also
act as tests.
"""

# pyright: reportUnnecessaryTypeIgnoreComment=true

from __future__ import annotations

import abc
import ast
import inspect
from pathlib import Path
from typing import TYPE_CHECKING, Any, assert_type

import morepath

if TYPE_CHECKING:
    from morepath.authentication import NoIdentity


class TypedApp(morepath.App):
    pass


class OtherApp(morepath.App):
    pass


class Model(abc.ABC):
    id: str = "a"

    @abc.abstractmethod
    def title(self) -> str: ...


class Document(Model):
    def title(self) -> str:
        return "document"


class Folder:
    pass


class Permission:
    pass


@TypedApp.path(path="documents/{id}", model=Document, variables=lambda d: {"id": d.id})
def get_document(id: str) -> Document | None:
    return Document()


@TypedApp.path(path="folders")
class FolderPath(Folder):
    pass


# abstract models are accepted
@TypedApp.view(model=Model)
def model_default(self: Model, request: morepath.Request[TypedApp]) -> str:
    return self.title()


# wider annotations are accepted
@TypedApp.view(model=Model, name="wider")
def model_wider(self: object, request: morepath.Request[morepath.App]) -> str:
    return "wider"


# stacked directives for different models
@TypedApp.json(model=Document, name="info")
@TypedApp.json(model=FolderPath, name="info")
def info(self: Document | FolderPath, request: morepath.Request) -> dict[str, Any]:
    return {}


with TypedApp.html(model=Document) as html:

    @html(name="html")
    def document_html(self: Document, request: morepath.Request) -> str:
        return ""


@TypedApp.permission_rule(model=Model, permission=Permission)
def permits(
    identity: morepath.Identity, obj: Model, permission: type[Permission]
) -> bool:
    return True


@TypedApp.permission_rule(model=Folder, permission=Permission, identity=None)
def permits_anonymous(
    app: TypedApp,
    identity: NoIdentity,
    obj: Folder,
    permission: type[Permission],
) -> bool:
    return True


@TypedApp.verify_identity()
def verify(identity: morepath.Identity) -> bool:
    return True


@TypedApp.dump_json(model=Document)
def dump_document(obj: Document, request: morepath.Request) -> dict[str, str]:
    return {"id": obj.id}


def load(request: morepath.Request) -> int:
    return 1


@TypedApp.view(model=Document, name="load", load=load)
def document_load(self: Document, request: morepath.Request, value: int) -> str:
    return ""


if TYPE_CHECKING:
    # the return type of the decorated function is kept
    assert_type(model_default(Document(), TypedApp().request({})), str)
    # decorating a class keeps the class
    assert_type(FolderPath(), FolderPath)

    @TypedApp.view(model=Document)  # type: ignore[arg-type]
    def wrong_model(self: Folder, request: morepath.Request) -> str:
        return ""

    @TypedApp.view(model=Document)  # type: ignore[arg-type]
    def wrong_app(self: Document, request: morepath.Request[OtherApp]) -> str:
        return ""

    @TypedApp.view(model=Document)  # type: ignore[arg-type]
    def missing_request(self: Document) -> str:
        return ""

    @TypedApp.path(path="x", model=Document)  # type: ignore[arg-type]
    def wrong_return() -> Folder:
        return Folder()


def test_typed_app_commits() -> None:
    TypedApp.commit()


def test_stub_matches_actions() -> None:
    stub = Path(morepath.__file__).with_name("_directive_types.pyi")
    classes = {
        node.name: node
        for node in ast.parse(stub.read_text()).body
        if isinstance(node, ast.ClassDef)
    }
    app = Path(morepath.__file__).with_name("app.py").read_text()
    checked = 0
    for node in ast.walk(ast.parse(app)):
        # name = cast("XDirective[Any]", directive(...))
        if not (
            isinstance(node, ast.Assign)
            and isinstance(node.value, ast.Call)
            and node.value.args
            and isinstance(node.value.args[0], ast.Constant)
            and str(node.value.args[0].value).endswith("Directive[Any]")
        ):
            continue
        target = node.targets[0]
        assert isinstance(target, ast.Name)
        action = getattr(morepath.App, target.id).action_factory
        expected = list(inspect.signature(action.__init__).parameters)[1:]
        stub_class = classes[str(node.value.args[0].value).split("[")[0]]
        overloads: list[list[str]] = []
        for item in stub_class.body:
            if isinstance(item, ast.FunctionDef) and item.name == "__call__":
                args = item.args
                names = [a.arg for a in [*args.args, *args.kwonlyargs]][1:]
                if args.kwarg is not None:
                    names.append(args.kwarg.arg)
                overloads.append(names)
        for names in overloads:
            assert names == expected[: len(names)], target.id
        assert max(map(len, overloads)) == len(expected), target.id
        checked += 1
    assert checked == 22
