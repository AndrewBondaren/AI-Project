"""Named internal schema traversal and support representations."""
from dataclasses import dataclass
from typing import NamedTuple
from app.dataModel.commandContracts.annotationSupport import CommandAnnotationSupport

class AliasBinding(NamedTuple):
    parameter: object
    value: object
    aliases: tuple[object, ...]

@dataclass(frozen=True)
class ExpandedAlias:
    annotation: object
    bindings: tuple[AliasBinding, ...]
    aliases: tuple[object, ...]

class AnnotationParts(NamedTuple):
    base: object
    metadata: tuple[object, ...]

@dataclass(frozen=True)
class MetadataSignature:
    metadata_type: type
    parameters: tuple[object, ...]

@dataclass(frozen=True)
class RegistrySignature:
    base: type
    owner_identity: int
    metadata: tuple[MetadataSignature, ...]

@dataclass(frozen=True)
class PreparedAnnotationSupport:
    declarations: CommandAnnotationSupport
    signatures: tuple[RegistrySignature, ...]
