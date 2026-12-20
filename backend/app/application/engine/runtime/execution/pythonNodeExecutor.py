"""Typed invocation only; preparation and validation belong to NodeRunner."""

from pydantic import BaseModel

from app.dataModel.engine.dag.errors.nodeError import NodeError

from app.application.engine.nodeTypes.pythonNode import PythonNode
from app.application.engine.registration.nodeRegistration import transaction_only


class PythonNodeExecutor:
    async def execute[I: BaseModel, O: BaseModel, E: NodeError](self, node: PythonNode[I, O, E], input: I) -> O:
        if transaction_only(type(node)):
            raise TypeError("transactional execution requires mode B")
        return await node.execute(input)
