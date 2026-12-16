import uuid
from unittest.mock import patch

from portality.app import app
from portality.models.account import Account
from doajtest.fixtures.accounts import AccountFixtureFactory

from doajtest.helpers import DoajTestCase

# The account blueprint is registered twice - once at /account, and once
# locale-prefixed at /<lang>/account (name "locale_account"). Both must
# behave the same way.
LOGIN_ROUTES = ('/account/login', '/en/account/login', '/fr/account/login')


class TestAccountLogin(DoajTestCase):

    def setUp(self):
        super().setUp()
        self.app_client = app.test_client()
        self.app_client.testing = True
        self.test_account = Account(**AccountFixtureFactory.make_publisher_source())
        self.test_account.set_password('correct-password')
        self.test_account.save(blocking=True)

    def tearDown(self):
        self.app_client.get('/account/logout', follow_redirects=True)
        super().tearDown()

    def test_01_correct_password_logs_in(self):
        """ Use test client to fill the login form with correct password for all login routes"""
        for route in LOGIN_ROUTES:
            with self.subTest(route=route):
                resp = self.app_client.post(route, data=dict(
                    user=self.test_account.email, password='correct-password', action='password_login'
                ), follow_redirects=True)
                self.assertEqual(resp.status_code, 200)
                self.assertIn(b'Welcome back', resp.data)
                self.app_client.get('/account/logout', follow_redirects=True)

    def test_02_incorrect_password_shows_error_not_500(self):
        """
        Regression test: an incorrect password used to 500 when the
        request went via the locale-prefixed route, because the handler
        builds a "reset your password" link with a relative
        url_for('.forgot'), and the blueprint's url_value_preprocessor
        stripped 'lang' from request.view_args before that call runs - so
        Flask has no value to fill in for the 'lang' that the
        locale_account.forgot rule requires, and url_for raises a
        werkzeug BuildError.
        """
        for route in LOGIN_ROUTES:
            with self.subTest(route=route):
                resp = self.app_client.post(route, data=dict(
                    user=self.test_account.email, password='wrong-password', action='password_login'
                ), follow_redirects=True)
                self.assertEqual(resp.status_code, 200)
                self.assertIn(b'password you entered is incorrect', resp.data)

    def test_02b_incorrect_password_reveals_password_section(self):
        """
        Regression test: the "incorrect password" error is attached to
        form.password.errors, which renders inside #password-section -
        but that div was unconditionally rendered with
        style="display: none;", so the error was left invisible unless
        the user happened to click "prefer to use a password?" again.
        _login_form.html now starts in password mode (section visible,
        buttons' disabled state flipped to match) whenever
        form.password.errors is set, so the error is visible on the
        very page it's rendered on.
        """
        for route in LOGIN_ROUTES:
            with self.subTest(route=route):
                # baseline: a plain GET has no error, so it should still
                # start collapsed
                fresh_resp = self.app_client.get(route, follow_redirects=True)
                self.assertIn(b'id="password-section" style="display: none;"', fresh_resp.data)

                resp = self.app_client.post(route, data=dict(
                    user=self.test_account.email, password='wrong-password', action='password_login'
                ), follow_redirects=True)
                self.assertEqual(resp.status_code, 200)
                # the section itself is no longer hidden...
                self.assertNotIn(b'id="password-section" style="display: none;"', resp.data)
                # ...and the buttons' disabled state has flipped to match
                self.assertIn(b'style="display: none;" disabled', resp.data)

    def test_03_unrecognised_account(self):
        """ Check the message reaches the frontend when the account isn't found"""
        for route in LOGIN_ROUTES:
            with self.subTest(route=route):
                resp = self.app_client.post(route, data=dict(
                    user='doesnotexist@example.com', password='whatever', action='password_login'
                ), follow_redirects=True)
                self.assertEqual(resp.status_code, 200)
                self.assertIn(b'Account not recognised', resp.data)

    def test_03b_no_password_account_same_response_as_unrecognised(self):
        """
        Regression test for issue #4184: an account that has registered but
        never completed setting a password (no 'password' key in its data at
        all) used to raise an uncaught KeyError out of Account.check_password,
        producing a 500. That KeyError is now caught in
        AccountService.verify_password_login and converted into an
        IllegalStatusException('no_password') - but the login view used to
        treat that as a generic "status" failure (a different flash message,
        in a different place on the page) to the "account doesn't exist" case.
        That let an attacker tell the two cases apart - i.e. confirm an email/
        username is registered even though it isn't usable yet - so both must
        now produce the exact same response.
        """
        no_password_account = Account(email="nopassword@example.com", name="No Password", id="nopassword")
        no_password_account.add_role('publisher')
        self.assertNotIn('password', no_password_account.data)
        no_password_account.save(blocking=True)

        for route in LOGIN_ROUTES:
            with self.subTest(route=route):
                resp = self.app_client.post(route, data=dict(
                    user=no_password_account.email, password='whatever', action='password_login'
                ), follow_redirects=True)
                self.assertEqual(resp.status_code, 200)
                self.assertIn(b'Account not recognised', resp.data)
                self.assertNotIn(b'Login could not be completed due to account status', resp.data)

    @patch('portality.bll.services.account.AccountService.send_login_code_email')
    def test_03d_no_password_account_get_link_same_as_unrecognised(self, mock_send_email):
        """#4184: get_link for a no-password account must not send an email or show the verify-code page."""
        acc = Account(email="nopwlink@example.com", name="No Password Link", id="nopwlink")
        acc.add_role('publisher')
        acc.save(blocking=True)

        for route in LOGIN_ROUTES:
            with self.subTest(route=route):
                resp = self.app_client.post(route, data=dict(user=acc.email, action='get_link'), follow_redirects=True)
                self.assertEqual(resp.status_code, 200)
                self.assertIn(b'Account not recognised', resp.data)
        mock_send_email.assert_not_called()

    @patch('portality.bll.services.account.AccountService.send_login_code_email')
    def test_03e_no_password_account_code_resend_not_sent(self, mock_send_email):
        """#4184: the verify-code 'resend' action must not email a no-password account."""
        acc = Account(email="nopwresend@example.com", name="No Password Resend", id="nopwresend")
        acc.add_role('publisher')
        acc.save(blocking=True)

        resp = self.app_client.post('/account/verify-code', data=dict(email=acc.email, action='resend'), follow_redirects=True)
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b'Account not recognised', resp.data)
        mock_send_email.assert_not_called()

    def test_03c_invalid_action_does_not_distinguish_existing_account(self):
        """
        Found while writing attacker-style regression tests for #4184: login()
        used to resolve the user (and raise NoSuchObjectException for a
        nonexistent one) BEFORE checking whether 'action' was one of the two
        values it understands. That meant an attacker could send
        action=<garbage> with a guessed username/email and use the response
        (generic "request problem" flash vs "account not recognised" field
        error) as an account-existence oracle, without ever needing to guess
        a password. Same leak class as the no_password case above, different
        trigger. Fixed by validating 'action' before resolving the user, so
        an invalid action fails identically either way.
        """
        for route in LOGIN_ROUTES:
            with self.subTest(route=route):
                existing_resp = self.app_client.post(route, data=dict(
                    user=self.test_account.email, password='x', action='garbage'
                ), follow_redirects=True)
                nonexistent_resp = self.app_client.post(route, data=dict(
                    user='doesnotexist999@example.com', password='x', action='garbage'
                ), follow_redirects=True)
                self.assertEqual(existing_resp.status_code, 200)
                self.assertEqual(nonexistent_resp.status_code, 200)
                self.assertNotIn(b'Account not recognised', existing_resp.data)
                self.assertNotIn(b'Account not recognised', nonexistent_resp.data)

    @patch('portality.bll.services.account.AccountService.send_login_code_email')
    def test_04_passwordless_request_link(self, mock_send_email):
        """
        Each login route needs its own account/email: the passwordless
        resend backoff (PWLESS_RESEND_MIN_INTERVAL) would otherwise block
        the 2nd and 3rd requests for the same email fired straight after
        the first, which has nothing to do with what's under test here.

        The email also needs to be unique per test *run*, not just per
        route: the backoff state lives in Redis, keyed by email, and
        isn't reset by DoajTestCase's per-test ES index isolation - a
        fixed email would accumulate resend counts across repeated runs
        and eventually trip the backoff for reasons unrelated to the
        test itself.
        """
        run_id = uuid.uuid4().hex[:8]
        for i, route in enumerate(LOGIN_ROUTES):
            with self.subTest(route=route):
                mock_send_email.reset_mock()
                email = f'pwless-{run_id}-{i}@example.com'
                account = Account.make_account(
                    username=f'pwlessuser{i}', name='Passwordless User', email=email, roles=['user']
                )
                account.set_password('correct-password')
                account.save()
                account.refresh()

                resp = self.app_client.post(route, data=dict(
                    user=email, action='get_link'
                ), follow_redirects=True)
                self.assertEqual(resp.status_code, 200)
                mock_send_email.assert_called_once()

    def test_05_apply_redirect_login_includes_password_toggle_script(self):
        """
        Regression test: /account/login?redirected=apply renders the
        login_to_apply template, which shares the login form markup
        (including the "Prefer to use a password?" link) with the plain
        login page via _login_form.html, but didn't carry over the JS
        that binds the toggle click handler - so on the apply flow the
        link was inert and never revealed the password field, even
        though it worked fine on the plain /login page.
        """
        for route in LOGIN_ROUTES:
            with self.subTest(route=route):
                plain_resp = self.app_client.get(route, follow_redirects=True)
                apply_resp = self.app_client.get(f'{route}?redirected=apply', follow_redirects=True)

                for resp in (plain_resp, apply_resp):
                    self.assertEqual(resp.status_code, 200)
                    # the toggle link/markup should be present on both...
                    self.assertIn(b'id="show-password"', resp.data)
                    # ...and so should the script that makes it work
                    self.assertIn(b"$('#show-password').on('click'", resp.data)

    def _incomplete_account(self):
        acc = Account.make_account(email="incomplete@example.com", username="incomplete", name="Incomplete", roles=['publisher'])
        acc.save(blocking=True)
        return acc

    def test_06_verify_code_no_password_same_as_unrecognised(self):
        """#4184: entering a code must not reveal an unfinished registration."""
        self._incomplete_account()
        for email in ('incomplete@example.com', 'doesnotexist@example.com'):
            resp = self.app_client.post('/account/verify-code', data=dict(email=email, code='000000'), follow_redirects=True)
            self.assertIn(b'Account not recognised', resp.data)

    @patch('portality.view.account.DOAJ.eventsService')
    def test_07_forgot_same_response_for_any_account(self, mock_events):
        """#4184: forgot password must not reveal whether an account exists."""
        self._incomplete_account()
        for un in ('incomplete@example.com', 'doesnotexist@example.com'):
            resp = self.app_client.post('/account/forgot', data=dict(un=un), follow_redirects=True)
            self.assertIn(b'If an account exists', resp.data)
            self.assertNotIn(b'not recognised', resp.data)
        mock_events.return_value.trigger.assert_called_once()

    @patch('portality.view.account.DOAJ.eventsService')
    def test_08_register_incomplete_same_response_as_new(self, mock_events):
        """#4184: registering an unfinished account's email looks like a new registration and changes nothing."""
        before = self._incomplete_account()
        for email in ('incomplete@example.com', 'brandnew@example.com'):
            resp = self.app_client.post('/account/register', data=dict(
                sender_email=email, name='Someone Else', identifier=Account.new_short_uuid(), hptimer='999999'
            ), follow_redirects=True)
            self.assertNotIn(b'already in use', resp.data)
            self.assertIn(email.encode(), resp.data)
        after = Account.pull('incomplete')
        self.assertEqual((after.name, after.role), (before.name, before.role))
        self.assertNotEqual(after.reset_token, before.reset_token)
        self.assertEqual(mock_events.return_value.trigger.call_count, 2)
