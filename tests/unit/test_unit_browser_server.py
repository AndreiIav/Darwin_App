import subprocess
from unittest.mock import call

import pytest


def test_ready_home_yields_url_and_cleans_up(browser_server_fakes):
    state = browser_server_fakes

    assert next(state.server) == "http://localhost:5001"
    state.popen.assert_called_once_with(["flask", "run", "--port", "5001"])
    state.http.assert_called_once_with("localhost", 5001, timeout=1)
    state.connection.request.assert_called_once_with("GET", "/")
    state.connection.close.assert_called_once()
    state.response.__exit__.assert_called_once()
    state.process.terminate.assert_not_called()
    assert state.sleeps == []

    state.server.close()
    state.process.terminate.assert_called_once()
    state.process.wait.assert_called_once_with(timeout=5)


def test_connection_failure_is_retried(browser_server_fakes):
    state = browser_server_fakes
    state.connection.request.side_effect = [ConnectionRefusedError(), None]

    assert next(state.server) == "http://localhost:5001"
    assert state.sleeps == [0.1]
    assert state.http.call_count == 2
    assert state.connection.close.call_count == 2


def test_exited_process_fails_setup_immediately(browser_server_fakes):
    state = browser_server_fakes
    state.process.poll.return_value = 2

    with pytest.raises(pytest.fail.Exception, match="exit code 2"):
        next(state.server)

    state.http.assert_not_called()
    state.process.terminate.assert_not_called()
    assert state.sleeps == []


def test_startup_timeout_fails_and_cleans_up(browser_server_fakes):
    state = browser_server_fakes
    state.connection.request.side_effect = TimeoutError()

    with pytest.raises(pytest.fail.Exception, match="within 30 seconds"):
        next(state.server)

    assert state.now == pytest.approx(30)
    assert state.connection.close.call_count == state.http.call_count
    state.process.terminate.assert_called_once()
    state.process.wait.assert_called_once_with(timeout=5)


@pytest.mark.parametrize("status", [302, 500])
def test_non_200_fails_immediately_and_cleans_up(browser_server_fakes, status):
    state = browser_server_fakes
    state.response.status = status

    with pytest.raises(pytest.fail.Exception, match=f"HTTP {status}"):
        next(state.server)

    state.http.assert_called_once()
    state.response.__exit__.assert_called_once()
    state.connection.close.assert_called_once()
    state.process.terminate.assert_called_once()
    assert state.sleeps == []


def test_test_failure_still_cleans_up(browser_server_fakes):
    state = browser_server_fakes
    next(state.server)

    with pytest.raises(ValueError, match="test failed"):
        state.server.throw(ValueError("test failed"))

    state.process.terminate.assert_called_once()
    state.process.wait.assert_called_once_with(timeout=5)


def test_termination_timeout_escalates_to_kill(browser_server_fakes):
    state = browser_server_fakes
    state.process.wait.side_effect = [subprocess.TimeoutExpired("flask", 5), 0]
    next(state.server)

    state.server.close()

    state.process.kill.assert_called_once()
    assert state.process.wait.call_args_list == [call(timeout=5), call(timeout=5)]


def test_request_timeout_is_capped_by_remaining_budget(browser_server_fakes):
    state = browser_server_fakes

    def delayed_connection(*args):
        state.now = 29.85
        state.connection.request.side_effect = None
        raise ConnectionRefusedError()

    state.connection.request.side_effect = delayed_connection

    assert next(state.server) == "http://localhost:5001"
    assert state.http.call_args.kwargs["timeout"] == pytest.approx(0.05)
    assert state.sleeps == [0.1]


def test_response_after_deadline_does_not_yield(browser_server_fakes):
    state = browser_server_fakes

    def late_response(*args):
        state.now = 30

    state.connection.request.side_effect = late_response

    with pytest.raises(pytest.fail.Exception, match="within 30 seconds"):
        next(state.server)

    state.process.terminate.assert_called_once()
