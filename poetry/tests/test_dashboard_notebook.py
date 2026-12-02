from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from memorization.models import MemorizationItem
from poetry.models import Poem, Verse


class DashboardNotebookTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user('notebook-reader')
        self.client.force_login(self.user)

    @patch('poetry.views.discover_work', return_value=None)
    def test_range_review_uses_its_own_first_line_and_defaults_to_discovery_when_done(self, discover):
        poem = Poem.objects.create(owner=self.user, title='بازهٔ مرور')
        first = Verse.objects.create(poem=poem, position=1, hemistich_1='شروع شعر')
        second = Verse.objects.create(poem=poem, position=2, hemistich_1='شروع بازه', hemistich_2='پاسخ مرور')
        item = MemorizationItem.objects.create(owner=self.user, poem=poem, scope='range', start_verse=second, end_verse=second)
        response = self.client.get('/')
        self.assertEqual(response.context['review_cue'], second)
        self.assertFalse(response.context['discovery_leaf'])
        self.assertNotEqual(response.context['review_cue'], first)
        item.due_at = timezone.now() + timedelta(days=1)
        item.save()
        response = self.client.get('/')
        self.assertIsNone(response.context['review_cue'])
        self.assertTrue(response.context['discovery_leaf'])

    def test_horizontal_shelf_can_load_all_pages_without_private_or_archived_poems(self):
        other = get_user_model().objects.create_user('other-notebook')
        Poem.objects.create(owner=other, title='شعر حساب دیگر')
        Poem.objects.create(owner=self.user, title='بایگانی محرمانه', archived_at=timezone.now())
        Poem.objects.bulk_create([Poem(owner=self.user, title=f'برگ {i}') for i in range(17)])
        seen = []
        for number in (1, 2, 3):
            response = self.client.get('/', {'recent_page': number}, HTTP_ACCEPT='application/json')
            self.assertEqual(response.status_code, 200)
            data = response.json()
            self.assertNotIn('شعر حساب دیگر', data['html'])
            self.assertNotIn('بایگانی محرمانه', data['html'])
            seen.append(data['html'].count('class="poem-card dashboard-poem-card"'))
            self.assertEqual(bool(data['next_url']), number < 3)
        self.assertEqual(seen, [8, 8, 1])
