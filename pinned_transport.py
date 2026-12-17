import ssl
import httpcore
import httpx


def normalize_host(host):
    if isinstance(host, bytes):
        host = host.decode("ascii")
    return host.rstrip(".").encode("idna").decode("ascii").lower()


class PinnedBackend(httpcore.AsyncNetworkBackend):
    def __init__(self, hostname, ip):
        self.hostname = normalize_host(hostname)
        self.ip = str(ip)
        self.backend = httpcore.AnyIOBackend()

    async def connect_tcp(
        self, host, port, timeout=None,
        local_address=None, socket_options=None
    ):
        if normalize_host(host) != self.hostname:
            raise httpcore.ConnectError("Unexpected hostname")

        return await self.backend.connect_tcp(
            self.ip,
            port,
            timeout=timeout,
            local_address=local_address,
            socket_options=socket_options
        )

    async def connect_unix_socket(
        self, path, timeout=None, socket_options=None
    ):
        raise httpcore.ConnectError("Unix sockets are disabled")

    async def sleep(self, seconds):
        await self.backend.sleep(seconds)


class PinnedHTTPTransport(httpx.AsyncHTTPTransport):
    def __init__(self, hostname, ip):
        super().__init__(
            verify=True,
            trust_env=False,
            retries=0
        )

        self._pool = httpcore.AsyncConnectionPool(
            ssl_context=ssl.create_default_context(),
            max_connections=1,
            max_keepalive_connections=0,
            retries=0,
            network_backend=PinnedBackend(hostname, ip)
        )
