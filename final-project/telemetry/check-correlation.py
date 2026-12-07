"""Make a request, then find its application log and HTTP server span by trace ID."""
import contextlib
import json
import secrets
import socket
import subprocess
import time
from urllib import error, request


@contextlib.contextmanager
def forward(namespace, service, remote_port):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    command = [
        "kubectl", "--context", "final-project", "-n", namespace,
        "port-forward", "--address", "127.0.0.1",
        f"service/{service}", f"{port}:{remote_port}",
    ]
    process = subprocess.Popen(command, stdout=subprocess.DEVNULL)
    try:
        until = time.monotonic() + 15
        while time.monotonic() < until:
            if process.poll() is not None:
                raise RuntimeError(f"kubectl port-forward {service} exited")
            try:
                with socket.create_connection(("127.0.0.1", port), timeout=0.25):
                    break
            except OSError:
                time.sleep(0.25)
        else:
            raise TimeoutError(f"Waiting for {service}")
        yield f"http://127.0.0.1:{port}"
    finally:
        process.terminate()
        process.wait(timeout=10)


def read_json(url, payload=None, headers=None):
    req = request.Request(url, headers={"Content-Type": "application/json", **(headers or {})})
    body = json.dumps(payload).encode() if payload is not None else None
    with request.urlopen(req, data=body, timeout=5) as response:
        return json.load(response)


def poll(get_result, description):
    until = time.monotonic() + 90
    while time.monotonic() < until:
        try:
            result = get_result()
            if result:
                return result
        except error.HTTPError as exc:
            if exc.code != 404:
                raise
        time.sleep(2)
    raise RuntimeError(description)


def main():
    with contextlib.ExitStack() as tasks:
        app = tasks.enter_context(forward("sentiment", "sentiment", 8080))
        es = tasks.enter_context(forward("telemetry", "elasticsearch", 9200))
        jaeger = tasks.enter_context(forward("telemetry", "jaeger", 16686))
        trace_id = secrets.token_hex(16)
        parent_id = secrets.token_hex(8)
        response = read_json(
            app + "/api/sentiment?text=hello",
            headers={"traceparent": f"00-{trace_id}-{parent_id}-01"},
        )
        print("GET /api/sentiment?text=hello", json.dumps(response), flush=True)
        print("traceId", trace_id, flush=True)
        assert response == {"sentiment": "positive"}
        query = {"query": {"term": {"traceId.keyword": trace_id}}, "size": 1}
        hits = poll(
            lambda: read_json(es + "/sentiment-logs-*/_search", query)["hits"]["hits"],
            "Request log missing from Elasticsearch",
        )
        event = hits[0]["_source"]
        assert event["message"] == "Sentiment classified" and event["sentiment"] == response["sentiment"]
        print("Elasticsearch index", hits[0]["_index"])
        print("Fluent Bit event", event["message"], "|", event["sentiment"], "| spanId", event["spanId"])
        traces = poll(
            lambda: read_json(jaeger + "/api/traces/" + trace_id)["data"],
            "Request trace missing from Jaeger",
        )
        spans = traces[0]["spans"]
        for span in spans:
            service = traces[0]["processes"][span["processID"]]["serviceName"]
            if service == "sentiment" and span["spanID"] == event["spanId"]:
                print("Jaeger service", service, "| operation", span["operationName"])
                print("Request log and trace match by traceId and spanId.")
                break
        else:
            raise AssertionError("Span missing in sentiment service")


if __name__ == "__main__":
    main()
