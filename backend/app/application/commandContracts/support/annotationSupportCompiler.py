"""Admission and preparation of trusted annotation configuration."""
from typing import get_args
from app.dataModel.commandContracts.annotationSupport import CommandAnnotationSupport, RegistryKeyAnnotationSupport
from ..annotationMatcher import annotation_parts, registry_signature
from ..schema.registryOwner import require_registry_owner
from ..schema.types import PreparedAnnotationSupport, RegistrySignature

class AnnotationSupportCompiler:
    def prepare(self, support: CommandAnnotationSupport) -> PreparedAnnotationSupport:
        if type(support) is not CommandAnnotationSupport or type(support.registry_keys) is not tuple:
            raise TypeError("expected exact CommandAnnotationSupport and tuple")
        signatures: list[RegistrySignature] = []
        for declaration in support.registry_keys:
            if type(declaration) is not RegistryKeyAnnotationSupport:
                raise TypeError("expected exact RegistryKeyAnnotationSupport")
            base, metadata = annotation_parts(declaration.annotation)
            signature = registry_signature(base, metadata)
            require_registry_owner(get_args(base)[0])
            if signature in signatures:
                raise ValueError("duplicate owning annotation")
            signatures.append(signature)
        return PreparedAnnotationSupport(support, tuple(signatures))
