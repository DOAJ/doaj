from portality import models, constants
from doajtest.testdrive.factory import TestDrive


class LoginNoPassword(TestDrive):

    def setup(self) -> dict:
        registered, pw = self.publisher_account(block=True)

        # as left by /account/register before the emailed link is followed: no password at all
        un = self.create_random_str()
        partial = models.Account.make_account(un + "@example.com", un, "Partial " + un, [constants.ROLE_API])
        partial.save(blocking=True)

        report = {}
        self.report_accounts([(registered, pw), (partial, None)], report)
        for entry, acc in zip(report["accounts"], (registered, partial)):
            entry["email"] = acc.email
        # the testdrive page can't display None values
        report["accounts"][1]["password"] = "(not set)"
        del report["accounts"][1]["api_key"]
        report["unregistered"] = {"email": self.create_random_str() + "@example.com"}
        return report

    def teardown(self, params) -> dict:
        self.teardown_accounts(params)
        return self.SUCCESS
