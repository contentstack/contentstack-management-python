"""This class takes a base URL as an argument when it's initialized, 
which is the endpoint for the RESTFUL API that we'll be interacting with.
The create(), read(), update(), and delete() methods each correspond to 
the CRUD operations that can be performed on the API """

import json
from ..common import Parameter
from .._errors import ArgumentException
from ..terms.terms import Terms
from .._messages import TAXONOMY_UID_REQUIRED, TAXONOMY_UID_NOT_ALLOWED, LOCALE_CODE_REQUIRED

class Taxonomy(Parameter):
    """
    This class takes a base URL as an argument when it's initialized, 
    which is the endpoint for the RESTFUL API that
    we'll be interacting with. The create(), read(), update(), and delete() 
    methods each correspond to the CRUD 
    operations that can be performed on the API """

    def __init__(self, client, taxonomy_uid: str):
        self.client = client
        self.taxonomy_uid = taxonomy_uid
        super().__init__(self.client)

        self.path = "taxonomies"

    def find(self):
        """
        This call fetches the list of all taxonomies available for a stack.
        :return: Json, with taxonomy details.

        -------------------------------
        [Example:]

            >>> import contentstack_management
            >>> client = contentstack_management.Client(authtoken='your_authtoken')
            >>> result = client.stack("api_key").taxonomy().find().json()

        -------------------------------
        """        
        return self.client.get(self.path, headers = self.client.headers, params = self.params)
    
      
    
    def fetch(self, taxonomy_uid: str = None):
        """
        The "Get a taxonomy" call returns information about a specific taxonomy available on the stack.
        :return: Json, with taxonomy details.
        -------------------------------
        [Example:]

            >>> import contentstack_management
            >>> client = contentstack_management.Client(authtoken='your_authtoken')
            >>> result = client.stack('api_key').taxonomy('taxonomy_uid').fetch('taxonomy_uid').json()

        -------------------------------
        """
        if taxonomy_uid is not None and taxonomy_uid != '':
            self.taxonomy_uid = taxonomy_uid
            
        self.validate_taxonomy_uid()
        url = f"{self.path}/{self.taxonomy_uid}"
        return self.client.get(url, headers = self.client.headers, params = self.params)
        
    
    def create(self, data: dict):
        """
        This call lets you add a new taxonomy to your stack.

        :param data: The `data` parameter is the payload that you want to send in the request body. It
        should be a dictionary or a JSON serializable object that you want to send as the request body
        :return: Json, with taxonomy details.

        -------------------------------
        [Example:]
            >>> data ={
            >>>        "taxonomy": {
            >>>            "uid": "taxonomy12345",
            >>>            "name": "Taxonomy 12345",
            >>>            "description": "Description for Taxonomy 1"
            >>>        }
            >>>        }
            >>> import contentstack_management
            >>> client = contentstack_management.Client(authtoken='your_authtoken')
            >>> result = client.stack('api_key').taxonomy().create(data).json()

        -------------------------------
        """
        
        data = json.dumps(data)
        return self.client.post(self.path, headers = self.client.headers, data=data, params = self.params)
    
    def update(self, data: dict, taxonomy_uid: str = None):
        """
        The "Update taxonomy" call will let you update the details

        :param data: The `data` parameter is the data that you want to update. It should be a dictionary
        or an object that can be serialized to JSON
        :return: Json, with updated taxonomy details.
        -------------------------------
        [Example:]
            >>> data ={
            >>>    "taxonomy": {
            >>>        "name": "Taxonomy 12345",
            >>>        "description": "Description updated for Taxonomy 12345"
            >>>    }
            >>>    }
            >>> import contentstack_management
            >>> client = contentstack_management.Client(authtoken='your_authtoken')
            >>> result = client.stack('api_key').taxonomy("taxonomy_uid").update(data).json()

        -------------------------------
        """
        
        if taxonomy_uid is not None and taxonomy_uid != '':
            self.taxonomy_uid = taxonomy_uid

        self.validate_taxonomy_uid()
        url = f"{self.path}/{self.taxonomy_uid}"
        data = json.dumps(data)
        return self.client.put(url, headers = self.client.headers, data=data, params = self.params)
    
    
    def delete(self, taxonomy_uid: str = None): 
        """
        The "Delete taxonomy" call deletes an existing taxonomy from your stack.
        :return: The delete() method returns the status code and message as a response.

        -------------------------------
        [Example:]

            >>> import contentstack_management
            >>> client = contentstack_management.Client(authtoken='your_authtoken')
            >>> result = result = client.stack('api_key').taxonomy('taxonomy_uid').delete('taxonomy_uid').json()

        -------------------------------
        """
        
        if taxonomy_uid is not None and taxonomy_uid != '':
            self.taxonomy_uid = taxonomy_uid
            
        self.validate_taxonomy_uid()
        url = f"{self.path}/{self.taxonomy_uid}"
        return self.client.delete(url, headers = self.client.headers, params = self.params)
    
        
    def validate_taxonomy_uid(self):
        if self.taxonomy_uid is None or '':
            raise ArgumentException(TAXONOMY_UID_REQUIRED)
        
    def terms(self, terms_uid: str = None):
        self.validate_taxonomy_uid()
        return Terms(self.client, self.taxonomy_uid, terms_uid)

    def publish(self, data: dict):
        """
        The "Publish taxonomies" call starts a job that publishes one or more taxonomies to the
        given environments and locales. It is collection-level: call it from taxonomy() without a
        Taxonomy UID.

        A 2xx response means the publish request was ACCEPTED and queued. It does not mean the
        publish has completed. To confirm the outcome, check the publish queue with
        `client.stack('api_key').publish_queue().find()`, or subscribe to the publish-failure webhooks.

        Note: a `branch` header set through `add_header` is written to the client-wide
        `client.client.headers` and stays set for later calls on the same client (params are per instance).

        :param data: The `data` parameter is the payload that you want to send in the request body.
        It should be a dictionary with `locales`, `environments` and `items`, where each item is `{"uid": ...}`.
        :return: Json, with the acknowledgement of the accepted publish request.

        -------------------------------
        [Example:]
            >>> data = {
            >>>     "locales": ["en-us"],
            >>>     "environments": ["development"],
            >>>     "items": [{"uid": "taxonomy_1"}]
            >>> }
            >>> import contentstack_management
            >>> client = contentstack_management.Client(authtoken='your_authtoken')
            >>> result = client.stack('api_key').taxonomy().publish(data).json()

        -------------------------------
        """
        if self.taxonomy_uid:
            raise ArgumentException(TAXONOMY_UID_NOT_ALLOWED)

        data = json.dumps(data)
        url = f"{self.path}/publish"
        return self.client.post(url, headers = self.client.headers, data=data, params = self.params)

    def unpublish(self, data: dict):
        """
        The "Unpublish taxonomies" call starts a job that unpublishes one or more taxonomies from the
        given environments and locales. It is collection-level: call it from taxonomy() without a
        Taxonomy UID. It takes the same payload as `publish`.

        Unpublish removes the taxonomy and its terms from the chosen environments and locales. Entries that
        reference its terms stay published, but the terms stop resolving in delivery responses.

        A 2xx response means the unpublish request was ACCEPTED and queued. It does not mean the
        unpublish has completed. To confirm the outcome, check the publish queue with
        `client.stack('api_key').publish_queue().find()`, or subscribe to the publish-failure webhooks.

        Note: a `branch` header set through `add_header` is written to the client-wide
        `client.client.headers` and stays set for later calls on the same client (params are per instance).

        :param data: The `data` parameter is the payload that you want to send in the request body.
        It should be a dictionary with `locales`, `environments` and `items`, where each item is `{"uid": ...}`.
        :return: Json, with the acknowledgement of the accepted unpublish request.

        -------------------------------
        [Example:]
            >>> data = {
            >>>     "locales": ["en-us"],
            >>>     "environments": ["development"],
            >>>     "items": [{"uid": "taxonomy_1"}]
            >>> }
            >>> import contentstack_management
            >>> client = contentstack_management.Client(authtoken='your_authtoken')
            >>> result = client.stack('api_key').taxonomy().unpublish(data).json()

        -------------------------------
        """
        if self.taxonomy_uid:
            raise ArgumentException(TAXONOMY_UID_NOT_ALLOWED)

        data = json.dumps(data)
        url = f"{self.path}/unpublish"
        return self.client.post(url, headers = self.client.headers, data=data, params = self.params)

    def localize(self, data: dict, locale: str):
        """
        The "Localize taxonomy" call creates a localized version of a taxonomy in the given locale.
        It is instance-level: call it from taxonomy(taxonomy_uid).

        :param data: The `data` parameter is the payload that you want to send in the request body,
        sent as given. It should be a dictionary, for example `{"taxonomy": {...}}`.
        :param locale: Required, must not be blank. The locale to localize the taxonomy into, for example `fr-fr`.
        :return: Json, with the localized taxonomy details.

        -------------------------------
        [Example:]
            >>> data = {
            >>>     "taxonomy": {
            >>>         "name": "Taxonomie 1",
            >>>         "description": "Description fr"
            >>>     }
            >>> }
            >>> import contentstack_management
            >>> client = contentstack_management.Client(authtoken='your_authtoken')
            >>> result = client.stack('api_key').taxonomy('taxonomy_uid').localize(data, 'fr-fr').json()

        -------------------------------
        """
        if not self.taxonomy_uid:
            raise ArgumentException(TAXONOMY_UID_REQUIRED)

        if not locale or not str(locale).strip():
            raise ArgumentException(LOCALE_CODE_REQUIRED)

        self.params['locale'] = locale
        url = f"{self.path}/{self.taxonomy_uid}"
        data = json.dumps(data)
        return self.client.post(url, headers = self.client.headers, data=data, params = self.params)

    def unlocalize(self, locale: str):
        """
        The "Unlocalize taxonomy" call removes the localized version of a taxonomy for the given locale.
        It is instance-level: call it from taxonomy(taxonomy_uid).
        The API responds with 204 No Content and an empty body, so the raw response is returned.

        :param locale: Required, must not be blank. The locale whose localized version of the taxonomy is removed,
        for example `fr-fr`. A missing locale is rejected so the call can never become a whole-taxonomy delete.
        :return: The raw response. The status code is 204 No Content on success.

        -------------------------------
        [Example:]
            >>> import contentstack_management
            >>> client = contentstack_management.Client(authtoken='your_authtoken')
            >>> result = client.stack('api_key').taxonomy('taxonomy_uid').unlocalize('fr-fr')

        -------------------------------
        """
        if not self.taxonomy_uid:
            raise ArgumentException(TAXONOMY_UID_REQUIRED)

        if not locale or not str(locale).strip():
            raise ArgumentException(LOCALE_CODE_REQUIRED)

        self.params['locale'] = locale
        url = f"{self.path}/{self.taxonomy_uid}"
        return self.client.delete(url, headers = self.client.headers, params = self.params)
        
    
    