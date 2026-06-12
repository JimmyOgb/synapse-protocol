# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }

from genlayer import *

import json
import typing


class SynapseCoprocessor(gl.Contract):
    # Single TreeMap — keys are prefixed strings:
    #   "owner"               -> contract owner address (str)
    #   "gateway"             -> authorized gateway address (str)
    #   "req:{request_id}"    -> JSON string of request data record
    state: TreeMap[str, str]

    def __init__(self):
        self.state = TreeMap()
        self.state["owner"]   = str(gl.message.sender_address)
        self.state["gateway"] = str(gl.message.sender_address)

    # ── helpers ────────────────────────────────────────────────────────

    def _req_key(self, request_id: str) -> str:
        return "req:" + request_id

    def _req_exists(self, request_id: str) -> bool:
        return self._req_key(request_id) in self.state

    # ── write methods ──────────────────────────────────────────────────

    @gl.public.write
    def set_gateway(self, new_gateway: str) -> typing.Any:
        """
        Updates the authorized gateway address.
        Only callable by the contract owner.

        Args:
            new_gateway: New gateway address string.
        """
        if str(gl.message.sender_address) != self.state["owner"]:
            raise Exception("Only owner can set the gateway.")

        self.state["gateway"] = new_gateway
        return True

    @gl.public.write
    def request_ai_reasoning(
        self,
        request_id: str,
        origin_chain: str,
        requester_address: str,
        task_type: str,
        input_data: str,
    ) -> typing.Any:
        """
        Accepts an AI reasoning request from the gateway, runs multi-node
        LLM consensus via gl.eq_principle.strict_eq, and stores the result.

        Args:
            request_id:        Unique identifier for this request.
            origin_chain:      Source chain name (e.g. "Ethereum", "Base").
            requester_address: Address of the requester on the origin chain.
            task_type:         Type of analysis (e.g. "sentiment", "risk", "fraud").
            input_data:        Raw data payload to analyze.

        Returns:
            True on success.
        """
        if str(gl.message.sender_address) != self.state["gateway"]:
            raise Exception("Unauthorized: only the gateway can submit requests.")

        if self._req_exists(request_id):
            raise Exception("Duplicate Request ID submitted.")

        # Store initial PENDING record
        initial_payload = json.dumps({
            "origin_chain":      origin_chain,
            "requester_address": requester_address,
            "task_type":         task_type,
            "input_data":        input_data,
            "status":            "PENDING",
            "ai_response":       "",
            "confidence_score":  0,
        })
        self.state[self._req_key(request_id)] = initial_payload

        # Capture locals for nondet closure
        tt  = task_type
        inp = input_data
        rid = request_id

        def reason() -> typing.Any:
            prompt = f"""
You are acting as a decentralized validator node for Synapse Protocol,
performing AI Reasoning-as-a-Service for an external blockchain application.

Task Type: {tt}
Target Data to Analyze: {inp}

Respond with the following JSON format:
{{
    "analysis_result": str,      // detailed text analysis summary
    "confidence_score": int      // integer between 0 and 100
}}
It is mandatory that you respond only using the JSON format above,
nothing else. Don't include any other words or characters,
your output must be only JSON without any formatting prefix or suffix.
This result should be perfectly parsable by a JSON parser without errors.
"""
            raw = (
                gl.nondet.exec_prompt(prompt)
                .replace("```json", "")
                .replace("```", "")
            )
            print(raw)
            return json.loads(raw)

        current_data = json.loads(self.state[self._req_key(rid)])

        try:
            data  = gl.eq_principle.strict_eq(reason)
            score = max(0, min(100, int(data["confidence_score"])))

            current_data["ai_response"]      = str(data["analysis_result"])
            current_data["confidence_score"] = score
            current_data["status"]           = "COMPLETED"

        except Exception:
            current_data["ai_response"]      = "Error executing AI consensus or parsing response."
            current_data["confidence_score"] = 0
            current_data["status"]           = "FAILED"

        self.state[self._req_key(rid)] = json.dumps(current_data)
        return True

    # ── view methods ───────────────────────────────────────────────────

    @gl.public.view
    def get_verified_response(self, request_id: str) -> str:
        """Returns the full AI reasoning result for a request ID as a JSON string."""
        if not self._req_exists(request_id):
            return '{"status": "NOT_FOUND"}'

        record = json.loads(self.state[self._req_key(request_id)])
        return json.dumps({
            "request_id":       request_id,
            "origin_chain":     record["origin_chain"],
            "status":           record["status"],
            "ai_response":      record["ai_response"],
            "confidence_score": record["confidence_score"],
            "proof_type":       "GenLayer Optimistic Consensus Proof",
        })

    @gl.public.view
    def get_request_status(self, request_id: str) -> str:
        """Returns the status string: PENDING | COMPLETED | FAILED | NOT_FOUND."""
        if not self._req_exists(request_id):
            return "NOT_FOUND"
        return json.loads(self.state[self._req_key(request_id)])["status"]

    @gl.public.view
    def get_owner(self) -> str:
        """Returns the contract owner address."""
        return self.state["owner"]

    @gl.public.view
    def get_gateway(self) -> str:
        """Returns the current authorized gateway address."""
        return self.state["gateway"]
