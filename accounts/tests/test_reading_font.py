from django.test import Client, TestCase
from django.urls import reverse

from accounts.models import User


class ReadingFontTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='font-reader', reading_size='largest', palette='forest')
        self.client.force_login(self.user)

    def test_font_change_preserves_other_preferences_and_is_rendered_on_other_pages(self):
        response = self.client.post(reverse('reading-font'), {'reading_font': 'simple'}, HTTP_ACCEPT='application/json')
        self.assertEqual(response.json()['reading_font'], 'simple')
        self.user.refresh_from_db()
        self.assertEqual((self.user.reading_font, self.user.reading_size, self.user.palette), ('simple', 'largest', 'forest'))
        self.assertContains(self.client.get(reverse('settings')), 'data-reading-font="simple"')
        self.assertContains(self.client.get(reverse('poems')), 'data-reading-font="simple"')
        self.client.post(reverse('reading-font'), {'reading_font': 'nastaliq'})
        self.user.refresh_from_db()
        self.assertEqual(self.user.reading_font, 'nastaliq')

    def test_invalid_unauthenticated_and_csrf_requests_cannot_change_font(self):
        response = self.client.post(reverse('reading-font'), {'reading_font': 'url(malicious)'}, HTTP_ACCEPT='application/json')
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.client.get(reverse('reading-font')).status_code, 405)
        csrf = Client(enforce_csrf_checks=True)
        csrf.force_login(self.user)
        self.assertEqual(csrf.post(reverse('reading-font'), {'reading_font': 'simple'}).status_code, 403)
        self.client.logout()
        self.assertEqual(self.client.post(reverse('reading-font'), {'reading_font': 'simple'}).status_code, 302)
        self.user.refresh_from_db()
        self.assertEqual(self.user.reading_font, 'nastaliq')

    def test_non_js_submission_does_not_redirect_to_an_external_site(self):
        response = self.client.post(reverse('reading-font'), {'reading_font': 'simple', 'next': '//example.org/'})
        self.assertRedirects(response, reverse('settings'))
