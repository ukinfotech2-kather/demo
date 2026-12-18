from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

User = get_user_model()


class PortalAuthTests(TestCase):
    def setUp(self):
        self.username = 'alice'
        self.password = 'Str0ngPass!2026'
        self.email = 'alice@example.com'
        self.user = User.objects.create_user(
            username=self.username,
            email=self.email,
            password=self.password,
            first_name='Alice',
            last_name='Smith',
        )
        self.login_url = reverse('portal:login')
        self.home_url = reverse('portal:home')
        self.logout_url = reverse('portal:logout')

    def test_unauthenticated_home_redirects_to_login(self):
        response = self.client.get(self.home_url)
        self.assertRedirects(response, f'{self.login_url}?next={self.home_url}')

    def test_login_page_renders_external_assets_without_inline_js(self):
        response = self.client.get(self.login_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="username"')
        self.assertContains(response, 'name="password"')
        self.assertContains(response, 'css/styles.css')
        self.assertContains(response, 'js/login.js')
        # Verify no inline script block bodies are emitted.
        self.assertNotContains(response, '<script>')

    def test_ajax_login_success(self):
        response = self.client.post(
            self.login_url,
            {'username': self.username, 'password': self.password},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertTrue(payload['ok'])
        self.assertEqual(payload['redirect_url'], self.home_url)

        home_response = self.client.get(self.home_url)
        self.assertEqual(home_response.status_code, 200)
        self.assertContains(home_response, self.username)
        self.assertContains(home_response, self.email)
        self.assertContains(home_response, 'Alice Smith')
        self.assertContains(home_response, 'Date Joined')

    def test_ajax_login_invalid_credentials_returns_json_error(self):
        response = self.client.post(
            self.login_url,
            {'username': self.username, 'password': 'wrong-password'},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(response.status_code, 400)
        payload = response.json()
        self.assertFalse(payload['ok'])
        self.assertTrue(payload['errors']['non_field_errors'])
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_ajax_login_missing_fields_returns_field_errors(self):
        response = self.client.post(
            self.login_url,
            {'username': '', 'password': ''},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(response.status_code, 400)
        payload = response.json()
        self.assertFalse(payload['ok'])
        self.assertIn('username', payload['errors']['fields'])
        self.assertIn('password', payload['errors']['fields'])

    def test_standard_post_login_and_invalid_credentials_fallback(self):
        bad_response = self.client.post(
            self.login_url,
            {'username': self.username, 'password': 'wrong'},
        )
        self.assertEqual(bad_response.status_code, 200)
        self.assertContains(
            bad_response,
            'Please enter a correct username and password.',
        )

        good_response = self.client.post(
            self.login_url,
            {'username': self.username, 'password': self.password},
        )
        self.assertRedirects(good_response, self.home_url)

    def test_open_redirect_is_blocked(self):
        response = self.client.post(
            f'{self.login_url}?next=https://evil.example/steal',
            {'username': self.username, 'password': self.password},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['redirect_url'], self.home_url)

    def test_authenticated_user_visiting_login_redirects_home(self):
        self.client.force_login(self.user)
        response = self.client.get(self.login_url)
        self.assertRedirects(response, self.home_url)

    def test_logout_post_clears_session_and_redirects(self):
        self.client.force_login(self.user)
        response = self.client.post(self.logout_url)
        self.assertRedirects(response, self.login_url)
        self.assertNotIn('_auth_user_id', self.client.session)

        home_response = self.client.get(self.home_url)
        self.assertRedirects(home_response, f'{self.login_url}?next={self.home_url}')

    def test_logout_get_not_allowed(self):
        self.client.force_login(self.user)
        response = self.client.get(self.logout_url)
        self.assertEqual(response.status_code, 405)
