"""Generate bounded demonstration traffic to the sentiment Ingress in this Minikube VM."""

from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection
from subprocess import check_output
from time import monotonic, sleep
from urllib.parse import urlencode

node_ip = check_output(["minikube", "-p", "final-project", "ip"], text=True).strip()
query = urlencode({"text": "very good friendly service " * 235})
deadline = monotonic() + 180


def send_requests():
    connection = HTTPConnection(node_ip, timeout=4)
    completed = 0
    failed = 0
    try:
        while monotonic() < deadline:
            start = monotonic()
            try:
                connection.request("GET", "/api/sentiment?" + query, headers={"Host": "sentiment.test"})
                response = connection.getresponse()
                response.read()
                if response.status == 200:
                    completed += 1
                else:
                    failed += 1
            except OSError:
                failed += 1
                connection.close()
            sleep(max(0, 0.1 - (monotonic() - start)))
    finally:
        connection.close()
    return completed, failed


if __name__ == "__main__":
    with ThreadPoolExecutor(max_workers=14) as pool:
        results = [pool.submit(send_requests) for _ in range(14)]
    counts = [result.result() for result in results]
    print(f"HTTP 200: {sum(item[0] for item in counts)}; failed: {sum(item[1] for item in counts)}")
