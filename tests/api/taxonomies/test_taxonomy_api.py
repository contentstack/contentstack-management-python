import unittest
import uuid
import contentstack_management
from tests.cred import get_credentials

credentials = get_credentials()
username = credentials["username"]
password = credentials["password"]
host = credentials["host"]
api_key = credentials["api_key"]
taxonomy_uid = credentials["taxonomy_uid"]



class TaxonomyApiTests(unittest.TestCase):

    def setUp(self):
        self.client = contentstack_management.Client(host=host)
        self.client.login(username, password)

    def test_get_all_taxonomy(self):
        response = self.client.stack(api_key).taxonomy().find()
        self.assertEqual(response.status_code, 200)

    def test_get_a_taxonomy(self):
        response = self.client.stack(api_key).taxonomy(taxonomy_uid).fetch()
        self.assertEqual(response.status_code, 200)

    def test_create(self):
        data = {
                "taxonomy": {
                    "uid": "taxonomy_1",
                    "name": "Taxonomy 1",
                    "description": "Description for Taxonomy 1"
                }
                }
        response = self.client.stack(api_key).taxonomy().create(data)
        self.assertEqual(response.status_code, 201)

    def test_update_taxonomy(self):
        data = {
                "taxonomy": {
                    "name": "Taxonomy 1",
                    "description": "Description updated for Taxonomy 1"
                }
                }
        response = self.client.stack(api_key).taxonomy(taxonomy_uid).update(data)
        self.assertEqual(response.status_code, 200)


    def test_delete_taxonomy(self):
        response = self.client.stack(api_key).taxonomy(taxonomy_uid).delete()
        self.assertEqual(response.status_code, 200)

    # Publish / unpublish / localize / unlocalize. Environments, locales and branches are looked up on the
    # stack that runs the suite; a test skips with a reason when the stack has none to use.
    # Taxonomies are created per test with a unique UID and deleted in cleanup.

    def _create_taxonomy(self):
        uid = f"sdk_it_{uuid.uuid4().hex[:8]}"
        data = {
            "taxonomy": {
                "uid": uid,
                "name": "SDK integration taxonomy",
                "description": "Created by the SDK integration tests"
            }
        }
        response = self.client.stack(api_key).taxonomy().create(data)
        self.assertEqual(response.status_code, 201)
        self.addCleanup(self._delete_taxonomy, uid)
        return uid

    def _delete_taxonomy(self, uid):
        response = self.client.stack(api_key).taxonomy(uid).delete()
        self.assertEqual(response.status_code, 200)

    def _environment_names(self):
        response = self.client.stack(api_key).environments().find()
        self.assertEqual(response.status_code, 200)
        return [env["name"] for env in response.json().get("environments", [])]

    def _locale_codes(self, exclude_master=False):
        response = self.client.stack(api_key).locale().find()
        self.assertEqual(response.status_code, 200)
        return [loc["code"] for loc in response.json().get("locales", [])
                if not (exclude_master and loc.get("default"))]

    def _branch_uids(self):
        # Unlike environments and locales, which every stack can list (so a failed listing fails the test),
        # branching is a plan feature: a stack without it cannot list branches, so the test skips here.
        # The skip reason names the HTTP status, so a real 401 or 5xx is named rather than silently passed.
        response = self.client.stack(api_key).branch().find()
        if not 200 <= response.status_code < 300:
            self.skipTest(f"could not list branches (HTTP {response.status_code}); "
                          "not treated as 'no main branch'")
        return [branch["uid"] for branch in response.json().get("branches", [])]

    def _unpublish_on_cleanup(self, data):
        # Publish leaves a job (and published state) on the stack: unpublish the same payload on cleanup.
        # Registered right after the publish call and before any assertion, so a failed assertion still cleans up,
        # and after _create_taxonomy's cleanup, so it runs before the taxonomy DELETE (LIFO).
        # Best effort: it never asserts and never raises, so a cleanup failure cannot error the test.
        def _unpublish():
            try:
                response = self.client.stack(api_key).taxonomy().unpublish(data)
                if not 200 <= response.status_code < 300:
                    print(f"[cleanup] unpublish returned {response.status_code}: {response.text}")
            except Exception as error:
                print(f"[cleanup] unpublish failed: {error}")
        self.addCleanup(_unpublish)

    def test_publish_one_taxonomy_to_one_environment_and_locale_returns_acknowledgement(self):
        environments = self._environment_names()
        locales = self._locale_codes()
        if not environments or not locales:
            self.skipTest("stack has no environment or locale to publish to")
        uid = self._create_taxonomy()
        data = {
            "locales": [locales[0]],
            "environments": [environments[0]],
            "items": [{"uid": uid}]
        }
        response = self.client.stack(api_key).taxonomy().publish(data)
        self._unpublish_on_cleanup(data)
        # The API accepts the publish job; it does not report that publishing completed.
        self.assertTrue(200 <= response.status_code < 300, response.text)
        body = response.json()
        self.assertTrue("notice" in body or "job_id" in body, body)

    def test_publish_multiple_locales_and_environments_returns_acknowledgement(self):
        environments = self._environment_names()
        locales = self._locale_codes()
        if len(environments) < 2 or len(locales) < 2:
            self.skipTest("stack needs at least two environments and two locales")
        uid = self._create_taxonomy()
        data = {
            "locales": locales[:2],
            "environments": environments[:2],
            "items": [{"uid": uid}]
        }
        response = self.client.stack(api_key).taxonomy().publish(data)
        self._unpublish_on_cleanup(data)
        self.assertTrue(200 <= response.status_code < 300, response.text)
        body = response.json()
        self.assertTrue("notice" in body or "job_id" in body, body)

    def test_publish_with_branch_header_returns_acknowledgement(self):
        environments = self._environment_names()
        locales = self._locale_codes()
        branches = self._branch_uids()
        if not environments or not locales:
            self.skipTest("stack has no environment or locale to publish with")
        if "main" not in branches:
            self.skipTest("stack has no branch named 'main'")
        uid = self._create_taxonomy()
        # Asserts only that publish accepts a `branch` header, not that routing changed.
        # Registered after _create_taxonomy's cleanup, so the shared header is removed
        # before the taxonomy DELETE runs (cleanups run last-in, first-out).
        self.addCleanup(self.client.client.headers.pop, "branch", None)
        data = {
            "locales": [locales[0]],
            "environments": [environments[0]],
            "items": [{"uid": uid}]
        }
        taxonomy = self.client.stack(api_key).taxonomy()
        taxonomy.add_header("branch", "main")
        response = taxonomy.publish(data)
        self._unpublish_on_cleanup(data)
        self.assertTrue(200 <= response.status_code < 300, response.text)
        body = response.json()
        self.assertTrue("notice" in body or "job_id" in body, body)

    def test_unpublish_one_taxonomy_returns_acknowledgement(self):
        environments = self._environment_names()
        locales = self._locale_codes()
        if not environments or not locales:
            self.skipTest("stack has no environment or locale to unpublish from")
        uid = self._create_taxonomy()
        data = {
            "locales": [locales[0]],
            "environments": [environments[0]],
            "items": [{"uid": uid}]
        }
        published = self.client.stack(api_key).taxonomy().publish(data)
        # The unpublish below is the test's subject and is also what undoes the publish, so a cleanup is registered
        # only when it did not succeed (a second unpublish after a 2xx would be redundant). It runs before any
        # assertion, so a failed publish assertion still leaves the stack unpublished. If it raises, or answers
        # non-2xx, the best-effort cleanup retries the same unpublish once (it never asserts or raises) before the
        # taxonomy DELETE; a raised exception still errors the test.
        try:
            response = self.client.stack(api_key).taxonomy().unpublish(data)
        except Exception:
            self._unpublish_on_cleanup(data)
            raise
        if not 200 <= response.status_code < 300:
            self._unpublish_on_cleanup(data)
        self.assertTrue(200 <= published.status_code < 300, published.text)
        # Like publish, the API accepts the job; it does not report that unpublishing completed.
        # The status code and body are not fully documented. This only checks for a 2xx and a notice or job_id.
        self.assertTrue(200 <= response.status_code < 300, response.text)
        body = response.json()
        self.assertTrue("notice" in body or "job_id" in body, body)

    def test_localize_taxonomy_into_non_master_locale(self):
        locales = self._locale_codes(exclude_master=True)
        if not locales:
            self.skipTest("stack has no non-master locale to localize into")
        uid = self._create_taxonomy()
        data = {
            "taxonomy": {
                "name": "SDK localized name",
                "description": "SDK localized description"
            }
        }
        response = self.client.stack(api_key).taxonomy(uid).localize(data, locales[0])
        self.assertIn(response.status_code, (200, 201), response.text)
        self.assertEqual(response.json()["taxonomy"]["uid"], uid)

    def test_unlocalize_taxonomy_returns_204_with_empty_body(self):
        locales = self._locale_codes(exclude_master=True)
        if not locales:
            self.skipTest("stack has no non-master locale to localize and unlocalize")
        uid = self._create_taxonomy()
        data = {"taxonomy": {"name": "SDK localized name"}}
        localized = self.client.stack(api_key).taxonomy(uid).localize(data, locales[0])
        self.assertIn(localized.status_code, (200, 201), localized.text)
        response = self.client.stack(api_key).taxonomy(uid).unlocalize(locales[0])
        self.assertEqual(response.status_code, 204)
        # 204 No Content: the body is empty and is not parsed as JSON.
        self.assertEqual(response.text, "")


if __name__ == '__main__':
    unittest.main()
