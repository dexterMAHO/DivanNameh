from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from poetry.models import Poem, TreasuryBook, TreasuryEntry
from poetry.services.treasury_state import treasury_state
from django.utils import timezone


class TreasuryStateTests(TestCase):
    def setUp(self):
        self.reader = get_user_model().objects.create_user('toolbox-reader')
        self.client.force_login(self.reader)
        self.book = TreasuryBook.objects.create(slug='toolbox', author='شاعر', publishes_text=True, dataset_digest='edition')
        self.rows = [('اول', 'دوم'), ('سوم', 'چهارم'), ('پنجم', 'ششم')]
        self.entry = TreasuryEntry.objects.create(book=self.book, key='work', title='اثر', kind='work', position=1, paragraphs=[text for pair in self.rows for text in pair])
        self.url = reverse('treasury-save', args=[self.book.slug, self.entry.key])

    def save(self, action, verses=()):
        response = self.client.post(self.url, {'action': action, 'verse': verses}, HTTP_ACCEPT='application/json')
        self.assertEqual(response.status_code, 200, response.content)
        return response.json()['treasury_state']

    def test_selection_and_whole_have_separate_saved_and_memory_coverage(self):
        self.assertEqual(self.save('library', [1]), {'saved_positions': [1], 'memory_positions': []})
        self.assertEqual(self.save('memorize', [2]), {'saved_positions': [1, 2], 'memory_positions': [2]})
        state = self.save('library-all')
        self.assertEqual(state, {'saved_positions': [1, 2, 3], 'memory_positions': [2]})
        self.assertEqual(self.client.get(self.entry.get_absolute_url()).context['treasury_state'], state)
        self.assertEqual(self.save('memorize')['memory_positions'], [1, 2, 3])

    def test_archived_changed_edition_and_other_owners_do_not_set_icons(self):
        self.save('memorize', [1])
        poem = Poem.objects.get(owner=self.reader)
        poem.archived_at = timezone.now()
        poem.save()
        self.assertEqual(treasury_state(self.reader, self.entry, self.rows)['saved_positions'], [])
        poem.archived_at = None
        poem.treasury_edition = 'older'
        poem.save()
        self.assertEqual(treasury_state(self.reader, self.entry, self.rows)['memory_positions'], [])
        poem.treasury_edition = 'edition'
        poem.save()
        other = get_user_model().objects.create_user('toolbox-other')
        self.assertEqual(treasury_state(other, self.entry, self.rows)['saved_positions'], [])
        changed = [('متن تازه', 'دوم'), *self.rows[1:]]
        self.assertEqual(treasury_state(self.reader, self.entry, changed)['saved_positions'], [])

    def test_pending_request_does_not_fill_memory_icon(self):
        from django.contrib.auth.hashers import make_password
        self.reader.action_password = make_password('toolbox-password')
        self.reader.save()
        response = self.client.post(self.url, {'action': 'memorize', 'operation_mode': 'request'}, HTTP_ACCEPT='application/json')
        self.assertTrue(response.json()['pending_approval'])
        self.assertEqual(treasury_state(self.reader, self.entry, self.rows)['memory_positions'], [])
