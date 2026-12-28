import socket
from unittest import TestCase
from unittest.mock import patch, Mock

import requests
from flask import Flask

from portality import constants
from portality.view import status

APPS = ['10.0.0.1:5050', '10.0.0.2:5050']
ES_HOSTS = [{'host': '10.0.0.3', 'port': 9200}, {'host': '10.0.0.4', 'port': 9200}]
REAL_GET = requests.get


def _response(data, status_code=200):
    return Mock(status_code=status_code, json=Mock(return_value=data))


class TestViewStatus(TestCase):
    """ The status page must always render, and report as unstable, when the machines it checks are unavailable.
    All outgoing requests are mocked, so no index is needed. """

    def setUp(self):
        self.overrides = {}  # url prefix -> exception to raise, response to return, or function to call
        self.timeouts = []

        web = Flask(__name__)
        web.register_blueprint(status.blueprint, url_prefix='/_status')
        self.client = web.test_client()

        bg_service = Mock()
        bg_service.create_background_status.return_value = {'status': constants.BG_STATUS_STABLE}
        bg_service.is_stable.side_effect = lambda val: val == constants.BG_STATUS_STABLE

        for p in [patch.dict(status.app.config, {'APP_MACHINES_INTERNAL_IPS': APPS, 'ELASTICSEARCH_HOSTS': ES_HOSTS}),
                  patch.object(status.requests, 'get', side_effect=self._get),
                  patch.object(status.DOAJ, 'backgroundTaskStatusService', return_value=bg_service)]:
            p.start()
            self.addCleanup(p.stop)

    def _get(self, url, timeout=None):
        self.timeouts.append(timeout)
        for prefix, result in self.overrides.items():
            if url.startswith(prefix):
                if isinstance(result, Exception):
                    raise result
                return result(url, timeout) if not isinstance(result, Mock) else result
        if url.endswith('/_status/stats'):
            return _response({'inode_used_pc': 10, 'writable': True, 'host': 'test'})
        if url.endswith('/_stats'):
            return _response({'_shards': {'total': 1, 'successful': 1}, 'indices': {}})
        if url.endswith('/_cluster/health'):
            return _response({'status': 'green'})
        return _response({})

    def _status(self):
        resp = self.client.get('/_status/')
        assert resp.status_code == 200
        return resp.get_json()

    def test_all_stable(self):
        res = self._status()
        assert res['stable'] is True
        assert 'apps reachable' in res['notes']
        assert 'cluster stable' in res['notes']

    def test_all_timeouts_fit_in_gunicorn_timeout(self):
        self._status()
        assert None not in self.timeouts
        # as production: 5 app servers, 2 index nodes, then the 2 cluster queries
        assert 7 * status.PING_TIMEOUT + 2 * status.ES_QUERY_TIMEOUT < 40

    def test_app_unreachable(self):
        for exc in [requests.exceptions.ReadTimeout(), requests.exceptions.ConnectTimeout(),
                    requests.exceptions.ConnectionError()]:
            with self.subTest(exc=type(exc).__name__):
                self.overrides = {'http://10.0.0.1': exc}
                res = self._status()
                # a healthy index must not hide the unreachable app
                assert res['stable'] is False
                assert '1 APPS UNREACHABLE' in res['notes']
                assert res['ping']['apps']['http://10.0.0.1:5050/_status/stats'] == 'UNREACHABLE: ' + type(exc).__name__
                assert res['ping']['apps']['http://10.0.0.2:5050/_status/stats']['writable'] is True

    def test_app_error_status(self):
        self.overrides = {'http://10.0.0.1': _response(None, status_code=502)}
        res = self._status()
        assert res['stable'] is False
        assert '1 APPS UNREACHABLE' in res['notes']

    def test_first_index_node_unreachable(self):
        self.overrides = {'http://10.0.0.3': requests.exceptions.ConnectTimeout()}
        res = self._status()
        assert res['stable'] is False
        assert '1 INDEXES UNREACHABLE' in res['notes']

    def test_cluster_not_green(self):
        self.overrides = {'http://10.0.0.4:9200/_cluster/health': _response({'status': 'yellow'})}
        res = self._status()
        assert res['stable'] is False
        assert 'CLUSTER UNSTABLE' in res['notes']

    def test_app_accepts_connection_but_never_responds(self):
        # an overloaded app server: the kernel completes the connection, but no worker is free to answer it
        with socket.create_server(('127.0.0.1', 0)) as server, patch.object(status, 'PING_TIMEOUT', 0.2):
            hung = 'http://127.0.0.1:{}/'.format(server.getsockname()[1])
            self.overrides = {'http://10.0.0.1': lambda url, timeout: REAL_GET(hung, timeout=timeout)}
            res = self._status()
        assert res['stable'] is False
        assert res['ping']['apps']['http://10.0.0.1:5050/_status/stats'] == 'UNREACHABLE: ReadTimeout'
