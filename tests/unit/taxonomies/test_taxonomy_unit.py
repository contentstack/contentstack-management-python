import inspect
import json
import unittest
import contentstack_management
from contentstack_management import _messages
from contentstack_management._errors import ArgumentException
from contentstack_management.taxonomies.taxonomy import Taxonomy
from tests.cred import get_credentials

credentials = get_credentials()
username = credentials["username"]
password = credentials["password"]
host = credentials["host"]
api_key = credentials["api_key"]
taxonomy_uid = credentials["taxonomy_uid"]

class taxonomyUnitTests(unittest.TestCase):

    def setUp(self):
        self.client = contentstack_management.Client(host=host)
        self.client.login(username, password)

    def test_get_all_taxonomy(self):
        response = self.client.stack(api_key).taxonomy().find()
        self.assertEqual(response.request.url, f"{self.client.endpoint}taxonomies")
        self.assertEqual(response.request.method, "GET")
        self.assertEqual(response.request.headers["Content-Type"], "application/json")
        self.assertEqual(response.request.body, None)

    def test_get_all_taxonomy_with_add_param(self):
        query = self.client.stack(api_key).taxonomy()
        query.add_param("include_branch", True)
        response = query.find()
        self.assertEqual(response.request.url, f"{self.client.endpoint}taxonomies?include_branch=True")
        self.assertEqual(response.request.method, "GET")
        self.assertEqual(response.request.headers["Content-Type"], "application/json")
        self.assertEqual(response.request.body, None)


    def test_get_a_taxonomy(self):
        response = self.client.stack(api_key).taxonomy(taxonomy_uid).fetch()
        self.assertEqual(response.request.url,
                         f"{self.client.endpoint}taxonomies/{taxonomy_uid}")
        self.assertEqual(response.request.method, "GET")
        self.assertEqual(response.request.headers["Content-Type"], "application/json")
        self.assertEqual(response.request.body, None)

    def test_create(self):
        data = {
            "taxonomy": {
                "uid": "taxonomy_1",
                "name": "Taxonomy 1",
                "description": "Description for Taxonomy 1"
            }
            }
        response = self.client.stack(api_key).taxonomy().create(data)
        self.assertEqual(response.request.url, f"{self.client.endpoint}taxonomies")
        self.assertEqual(response.request.method, "POST")
        self.assertEqual(response.request.headers["Content-Type"], "application/json")

    def test_update_taxonomy(self):
        data = {
                "taxonomy": {
                    "name": "Taxonomy 1",
                    "description": "Description updated for Taxonomy 1"
                }
                }
        response = self.client.stack(api_key).taxonomy(taxonomy_uid).update(data)
        self.assertEqual(response.request.url,
                         f"{self.client.endpoint}taxonomies/{taxonomy_uid}")
        self.assertEqual(response.request.method, "PUT")
        self.assertEqual(response.request.headers["Content-Type"], "application/json")


    def test_delete_taxonomy(self):
        response = self.client.stack(api_key).taxonomy(taxonomy_uid).delete()
        self.assertEqual(response.request.url, f"{self.client.endpoint}taxonomies/{taxonomy_uid}")
        self.assertEqual(response.request.method, "DELETE")

    # ---- publish / localize / unlocalize ----

    def _publish_payload(self, locales=None, environments=None, items=None):
        return {
            "locales": ["en-us"] if locales is None else locales,
            "environments": ["development"] if environments is None else environments,
            "items": [{"uid": "taxonomy_1"}] if items is None else items,
        }

    def test_publish_one_taxonomy_to_one_environment_and_locale_posts_flat_body(self):
        data = self._publish_payload()
        response = self.client.stack(api_key).taxonomy().publish(data)
        self.assertEqual(response.request.url, f"{self.client.endpoint}taxonomies/publish")
        self.assertEqual(response.request.method, "POST")
        self.assertEqual(response.request.headers["Content-Type"], "application/json")
        self.assertEqual(json.loads(response.request.body), data)

    def test_publish_multiple_locales_and_environments_sends_all_in_one_request(self):
        data = self._publish_payload(locales=["en-us", "fr-fr"], environments=["development", "production"])
        response = self.client.stack(api_key).taxonomy().publish(data)
        body = json.loads(response.request.body)
        self.assertEqual(body["locales"], ["en-us", "fr-fr"])
        self.assertEqual(body["environments"], ["development", "production"])
        self.assertEqual(response.request.method, "POST")

    def test_publish_with_branch_sends_branch_header_and_no_branch_query_param(self):
        taxonomy = self.client.stack(api_key).taxonomy()
        taxonomy.add_header("branch", "feature_branch")
        response = taxonomy.publish(self._publish_payload())
        self.assertEqual(response.request.headers["branch"], "feature_branch")
        self.assertNotIn("branch", response.request.url)
        self.assertEqual(response.request.url, f"{self.client.endpoint}taxonomies/publish")

    def test_localize_posts_to_uid_with_locale_query_and_body_as_given(self):
        data = {"taxonomy": {"name": "Taxonomie 1", "description": "Description fr"}}
        response = self.client.stack(api_key).taxonomy(taxonomy_uid).localize(data, "fr-fr")
        self.assertEqual(response.request.url,
                         f"{self.client.endpoint}taxonomies/{taxonomy_uid}?locale=fr-fr")
        self.assertEqual(response.request.method, "POST")
        self.assertEqual(json.loads(response.request.body), data)

    def test_unlocalize_deletes_uid_with_locale_query_and_no_body(self):
        response = self.client.stack(api_key).taxonomy(taxonomy_uid).unlocalize("fr-fr")
        self.assertEqual(response.request.url,
                         f"{self.client.endpoint}taxonomies/{taxonomy_uid}?locale=fr-fr")
        self.assertEqual(response.request.method, "DELETE")
        self.assertEqual(response.request.body, None)

    def test_publish_items_carry_uid_only_and_never_term_uid(self):
        data = self._publish_payload(items=[{"uid": "taxonomy_1"}, {"uid": "taxonomy_2"}])
        response = self.client.stack(api_key).taxonomy().publish(data)
        body = json.loads(response.request.body)
        self.assertEqual(body["items"], [{"uid": "taxonomy_1"}, {"uid": "taxonomy_2"}])
        self.assertNotIn("term_uid", response.request.body)

    def test_publish_docstring_says_2xx_means_accepted_and_points_at_monitoring(self):
        doc = (Taxonomy.publish.__doc__ or "").lower()
        self.assertIn("accepted", doc)
        self.assertIn("2xx", doc)
        self.assertTrue("publish queue" in doc or "publish-queue" in doc)
        self.assertIn("webhook", doc)
        self.assertIn("add_header", doc)
        self.assertIn("publish_queue().find()", doc)
        self.assertIn("client.client.headers", doc)

    def test_publish_on_uid_bound_instance_raises_argument_exception(self):
        taxonomy = self.client.stack(api_key).taxonomy(taxonomy_uid)
        with self.assertRaises(ArgumentException) as ctx:
            taxonomy.publish(self._publish_payload())
        self.assertEqual(str(ctx.exception), _messages.TAXONOMY_UID_NOT_ALLOWED)

    def test_localize_without_uid_raises_argument_exception(self):
        taxonomy = self.client.stack(api_key).taxonomy()
        with self.assertRaises(ArgumentException) as ctx:
            taxonomy.localize({"taxonomy": {"name": "x"}}, "fr-fr")
        self.assertEqual(str(ctx.exception), _messages.TAXONOMY_UID_REQUIRED)

    def test_unlocalize_without_uid_raises_argument_exception(self):
        taxonomy = self.client.stack(api_key).taxonomy()
        with self.assertRaises(ArgumentException) as ctx:
            taxonomy.unlocalize("fr-fr")
        self.assertEqual(str(ctx.exception), _messages.TAXONOMY_UID_REQUIRED)

    def test_localize_with_none_locale_raises_argument_exception(self):
        self._assert_locale_guard(lambda t, locale: t.localize({"taxonomy": {"name": "x"}}, locale), [None])

    def test_localize_with_blank_locale_raises_argument_exception(self):
        self._assert_locale_guard(lambda t, locale: t.localize({"taxonomy": {"name": "x"}}, locale), ["", "   "])

    def test_unlocalize_with_none_locale_raises_argument_exception(self):
        self._assert_locale_guard(lambda t, locale: t.unlocalize(locale), [None])

    def test_unlocalize_with_blank_locale_raises_argument_exception(self):
        self._assert_locale_guard(lambda t, locale: t.unlocalize(locale), ["", "   "])

    def _assert_locale_guard(self, call, locales):
        for locale in locales:
            with self.subTest(locale=locale):
                taxonomy = self.client.stack(api_key).taxonomy(taxonomy_uid)
                with self.assertRaises(ArgumentException) as ctx:
                    call(taxonomy, locale)
                self.assertEqual(str(ctx.exception), _messages.LOCALE_CODE_REQUIRED)
                self.assertNotIn("locale", taxonomy.params)

    def test_publish_with_empty_string_uid_is_treated_as_collection_level(self):
        # "" is falsy: the publish guard rejects only a truthy uid (arch contract), so an
        # empty uid stays collection-level and publish must still POST to taxonomies/publish.
        response = self.client.stack(api_key).taxonomy("").publish(self._publish_payload())
        self.assertEqual(response.request.url, f"{self.client.endpoint}taxonomies/publish")

    def test_localize_with_empty_string_uid_raises_argument_exception(self):
        taxonomy = self.client.stack(api_key).taxonomy("")
        with self.assertRaises(ArgumentException) as ctx:
            taxonomy.localize({"taxonomy": {"name": "x"}}, "fr-fr")
        self.assertEqual(str(ctx.exception), _messages.TAXONOMY_UID_REQUIRED)

    def test_unlocalize_with_empty_string_uid_raises_argument_exception(self):
        taxonomy = self.client.stack(api_key).taxonomy("")
        with self.assertRaises(ArgumentException) as ctx:
            taxonomy.unlocalize("fr-fr")
        self.assertEqual(str(ctx.exception), _messages.TAXONOMY_UID_REQUIRED)

    def test_publish_sends_empty_locales_environments_and_items_as_given(self):
        data = {"locales": [], "environments": [], "items": []}
        response = self.client.stack(api_key).taxonomy().publish(data)
        self.assertEqual(response.request.method, "POST")
        self.assertEqual(json.loads(response.request.body), data)

    def test_localize_locale_argument_wins_over_previously_added_locale_param(self):
        taxonomy = self.client.stack(api_key).taxonomy(taxonomy_uid)
        taxonomy.add_param("locale", "de-de")
        response = taxonomy.localize({"taxonomy": {"name": "x"}}, "fr-fr")
        self.assertEqual(response.request.url,
                         f"{self.client.endpoint}taxonomies/{taxonomy_uid}?locale=fr-fr")

    def test_unlocalize_locale_argument_wins_over_previously_added_locale_param(self):
        taxonomy = self.client.stack(api_key).taxonomy(taxonomy_uid)
        taxonomy.add_param("locale", "de-de")
        response = taxonomy.unlocalize("fr-fr")
        self.assertEqual(response.request.url,
                         f"{self.client.endpoint}taxonomies/{taxonomy_uid}?locale=fr-fr")

    def test_publish_params_do_not_leak_into_a_later_taxonomy_instance(self):
        first = self.client.stack(api_key).taxonomy()
        first.add_param("include_branch", True)
        first_response = first.publish(self._publish_payload())
        self.assertEqual(first_response.request.url,
                         f"{self.client.endpoint}taxonomies/publish?include_branch=True")
        second = self.client.stack(api_key).taxonomy()
        response = second.publish(self._publish_payload())
        self.assertEqual(response.request.url, f"{self.client.endpoint}taxonomies/publish")

    def test_localize_added_param_reaches_url_alongside_locale(self):
        taxonomy = self.client.stack(api_key).taxonomy(taxonomy_uid)
        taxonomy.add_param("include_branch", True)
        response = taxonomy.localize({"taxonomy": {"name": "x"}}, "fr-fr")
        self.assertIn("include_branch=True", response.request.url)
        self.assertIn("locale=fr-fr", response.request.url)

    def test_unlocalize_added_param_reaches_url_alongside_locale(self):
        taxonomy = self.client.stack(api_key).taxonomy(taxonomy_uid)
        taxonomy.add_param("include_branch", True)
        response = taxonomy.unlocalize("fr-fr")
        self.assertIn("include_branch=True", response.request.url)
        self.assertIn("locale=fr-fr", response.request.url)

    def test_publish_signature_is_exactly_self_and_data(self):
        self.assertEqual(list(inspect.signature(Taxonomy.publish).parameters), ["self", "data"])

    # ---- unpublish ----

    def test_unpublish_one_taxonomy_from_one_environment_and_locale_posts_flat_body(self):
        data = self._publish_payload()
        response = self.client.stack(api_key).taxonomy().unpublish(data)
        self.assertEqual(response.request.url, f"{self.client.endpoint}taxonomies/unpublish")
        self.assertEqual(response.request.method, "POST")
        self.assertEqual(response.request.headers["Content-Type"], "application/json")
        self.assertEqual(json.loads(response.request.body), data)

    def test_unpublish_multiple_locales_and_environments_sends_all_in_one_request(self):
        data = self._publish_payload(locales=["en-us", "fr-fr"], environments=["development", "production"])
        response = self.client.stack(api_key).taxonomy().unpublish(data)
        body = json.loads(response.request.body)
        self.assertEqual(body["locales"], ["en-us", "fr-fr"])
        self.assertEqual(body["environments"], ["development", "production"])
        self.assertEqual(response.request.method, "POST")

    def test_unpublish_with_branch_sends_branch_header_and_no_branch_query_param(self):
        taxonomy = self.client.stack(api_key).taxonomy()
        taxonomy.add_header("branch", "feature_branch")
        response = taxonomy.unpublish(self._publish_payload())
        self.assertEqual(response.request.headers["branch"], "feature_branch")
        self.assertNotIn("branch", response.request.url)
        self.assertEqual(response.request.url, f"{self.client.endpoint}taxonomies/unpublish")

    def test_unpublish_items_carry_uid_only_and_never_term_uid(self):
        data = self._publish_payload(items=[{"uid": "taxonomy_1"}, {"uid": "taxonomy_2"}])
        response = self.client.stack(api_key).taxonomy().unpublish(data)
        body = json.loads(response.request.body)
        self.assertEqual(body["items"], [{"uid": "taxonomy_1"}, {"uid": "taxonomy_2"}])
        self.assertNotIn("term_uid", response.request.body)

    def test_unpublish_docstring_says_2xx_means_accepted_and_points_at_monitoring(self):
        doc = (Taxonomy.unpublish.__doc__ or "").lower()
        self.assertIn("accepted", doc)
        self.assertIn("2xx", doc)
        self.assertIn("publish_queue().find()", doc)
        self.assertIn("webhook", doc)

    def test_unpublish_docstring_documents_what_unpublish_removes_and_what_stays_published(self):
        doc = (Taxonomy.unpublish.__doc__ or "").lower()
        self.assertIn("removes the taxonomy and its terms", doc)
        self.assertIn("entries", doc)
        self.assertIn("stay published", doc)
        self.assertIn("stop resolving", doc)

    def test_unpublish_on_uid_bound_instance_raises_argument_exception(self):
        taxonomy = self.client.stack(api_key).taxonomy(taxonomy_uid)
        with self.assertRaises(ArgumentException) as ctx:
            taxonomy.unpublish(self._publish_payload())
        self.assertEqual(str(ctx.exception), _messages.TAXONOMY_UID_NOT_ALLOWED)
        # The shared message names both calls, so an unpublish error does not read as a publish-only rule.
        self.assertIn("Publish and unpublish are collection-level", str(ctx.exception))

    def test_unpublish_with_empty_string_uid_is_treated_as_collection_level(self):
        # Same as publish: "" is falsy, so the guard rejects only a truthy uid.
        response = self.client.stack(api_key).taxonomy("").unpublish(self._publish_payload())
        self.assertEqual(response.request.url, f"{self.client.endpoint}taxonomies/unpublish")

    def test_unpublish_sends_empty_locales_environments_and_items_as_given(self):
        data = {"locales": [], "environments": [], "items": []}
        response = self.client.stack(api_key).taxonomy().unpublish(data)
        self.assertEqual(response.request.method, "POST")
        self.assertEqual(json.loads(response.request.body), data)

    def test_unpublish_params_do_not_leak_into_a_later_taxonomy_instance(self):
        first = self.client.stack(api_key).taxonomy()
        first.add_param("include_branch", True)
        first_response = first.unpublish(self._publish_payload())
        self.assertEqual(first_response.request.url,
                         f"{self.client.endpoint}taxonomies/unpublish?include_branch=True")
        second = self.client.stack(api_key).taxonomy()
        response = second.unpublish(self._publish_payload())
        self.assertEqual(response.request.url, f"{self.client.endpoint}taxonomies/unpublish")

    def test_unpublish_signature_is_exactly_self_and_data(self):
        self.assertEqual(list(inspect.signature(Taxonomy.unpublish).parameters), ["self", "data"])
