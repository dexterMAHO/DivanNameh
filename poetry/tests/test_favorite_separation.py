import importlib
import uuid

from django.apps import apps
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from memorization.models import MemorizationItem, ReviewLog
from memorization.services.reviews import rate_item
from poetry.explore_views import _row_key
from poetry.models import ExplorePost, FavoriteVerse, Poem, TreasuryBook, TreasuryEntry, Verse
from poetry.services.discovery import choose_random_poem
from poetry.services.library_transfer import apply_plan, export_row, validate_row
from poetry.services.tags import save_tag


class FavoriteSeparationTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user('independent-favorites')
        self.client.force_login(self.user)
        self.book = TreasuryBook.objects.create(slug='independent', author='شاعر آزمایشی', publishes_text=True, dataset_digest='edition')
        self.work = TreasuryEntry.objects.create(book=self.book, key='work', kind='work', position=1, title='شعر مستقل',
            paragraphs=['مصرع یک', 'مصرع دو', 'مصرع سه', 'مصرع چهار'])
        self.url = reverse('treasury-save', args=[self.book.slug, self.work.key])

    def save(self, action, **data):
        response = self.client.post(self.url, {'action': action, **data}, HTTP_ACCEPT='application/json')
        self.assertEqual(response.status_code, 200, response.content)
        return response.json()

    def test_treasury_favorite_is_independent_of_library_and_its_saved_icon(self):
        state = self.save('favorite:2')['treasury_state']
        poem = Poem.objects.get(owner=self.user)
        self.assertFalse(poem.in_library)
        self.assertEqual(state['saved_positions'], [])
        self.assertContains(self.client.get(self.work.get_absolute_url()), 'value="unfavorite:2"')
        self.assertEqual(self.client.get('/poems/').context['page'].paginator.count, 0)
        self.assertEqual(self.client.get('/').context['poem_count'], 0)
        self.assertEqual(self.client.get('/').context['favorite_count'], 1)
        self.assertEqual(self.client.get('/poets/').context['page'].paginator.count, 0)
        topic = save_tag(self.user, 'موضوع مستقل')
        poem.tags.add(topic)
        self.assertEqual(self.client.get('/topics/').context['tags'][0].poem_count, 0)
        self.assertIsNone(choose_random_poem(self.user))
        self.assertEqual(self.client.get('/favorites/').context['page'].paginator.count, 1)
        self.save('unfavorite:2')
        poem.refresh_from_db()
        self.assertFalse(poem.in_library)
        self.assertFalse(FavoriteVerse.objects.filter(owner=self.user).exists())

    def test_explicit_save_promotes_without_losing_favorite_or_creating_duplicate(self):
        self.save('favorite:1', from_discovery='1')
        original = FavoriteVerse.objects.get(owner=self.user)
        state = self.save('library-all', from_discovery='1')['treasury_state']
        poem = Poem.objects.get(owner=self.user)
        self.assertTrue(poem.in_library)
        self.assertEqual(state['saved_positions'], [1, 2])
        self.assertEqual(FavoriteVerse.objects.get(owner=self.user), original)
        self.save('unfavorite:1', from_discovery='1')
        self.assertEqual(self.client.get('/poems/').context['page'].paginator.count, 1)

    def test_explore_favorite_does_not_count_as_a_library_save(self):
        post = ExplorePost.objects.create(author=self.user, title='پست', poet_name='شاعر', rows=[['الف', 'ب']], status='published')
        url = reverse('explore-action', args=[post.pk])
        self.client.post(url, {'intent': 'favorite', 'position': 1, 'row_key': _row_key(post.rows[0])})
        poem = post.saves.get().poem
        self.assertFalse(poem.in_library)
        self.assertEqual(self.client.get('/explore/').context['post_page'][0].save_count, 0)
        self.assertEqual(self.client.get(post.get_absolute_url()).context['post'].save_count, 0)
        self.client.post(url, {'intent': 'save'})
        poem.refresh_from_db()
        self.assertTrue(poem.in_library)
        self.assertEqual(self.client.get('/explore/').context['post_page'][0].save_count, 1)
        self.assertEqual(Poem.objects.filter(owner=self.user).count(), 1)

    def test_existing_library_poem_can_be_starred_and_hidden_poem_can_be_saved_explicitly(self):
        poem = Poem.objects.create(owner=self.user, title='شعر خانه')
        verse = Verse.objects.create(poem=poem, position=1, hemistich_1='الف')
        self.client.post(reverse('favorite', args=[verse.pk]))
        poem.refresh_from_db()
        self.assertTrue(poem.in_library)
        poem.in_library = False
        poem.save()
        self.assertContains(self.client.get(poem.get_absolute_url()), 'افزودن به خانه اشعار')
        url = reverse('poem-add-library', args=[poem.pk])
        self.assertEqual(self.client.get(url).status_code, 405)
        other = get_user_model().objects.create_user('other-independent')
        self.client.force_login(other)
        self.assertEqual(self.client.post(url).status_code, 404)
        self.client.force_login(self.user)
        for _ in range(2):
            self.client.post(url)
        poem.refresh_from_db()
        self.assertTrue(poem.in_library)
        self.assertEqual(FavoriteVerse.objects.filter(owner=self.user).count(), 1)

    def test_requested_legacy_move_preserves_text_favorites_and_review_history(self):
        poem = Poem.objects.create(owner=self.user, title='شعر قدیمی')
        Verse.objects.create(poem=poem, position=1, hemistich_1='بیت قدیمی')
        favorite = FavoriteVerse.objects.create(owner=self.user, verse=poem.verses.get())
        item = MemorizationItem.objects.create(owner=self.user, poem=poem, scope='full')
        rate_item(self.user, item.pk, 'good', uuid.uuid4())
        untouched = Poem.objects.create(owner=self.user, title='بدون شاه‌بیت')
        migrate = importlib.import_module('poetry.migrations.0019_separate_favorites_from_library')
        migrate.separate_existing_favorites(apps, None)
        poem.refresh_from_db()
        untouched.refresh_from_db()
        self.assertFalse(poem.in_library)
        self.assertTrue(untouched.in_library)
        self.assertTrue(FavoriteVerse.objects.filter(pk=favorite.pk).exists())
        self.assertTrue(ReviewLog.objects.filter(item=item).exists())
        self.assertEqual(poem.verses.get().hemistich_1, 'بیت قدیمی')
        self.assertEqual(self.client.get('/memorize/').context['page'].paginator.count, 1)

    def test_backup_round_trip_preserves_independent_membership_and_favorite(self):
        self.save('favorite:1')
        poem = Poem.objects.get(owner=self.user)
        row = validate_row(export_row(poem))
        self.assertFalse(row['in_library'])
        other = get_user_model().objects.create_user('backup-independent')
        apply_plan(other, [row])
        restored = Poem.objects.get(owner=other)
        self.assertFalse(restored.in_library)
        self.assertEqual(FavoriteVerse.objects.filter(owner=other).count(), 1)

    def test_favoriting_archived_work_does_not_restore_it_to_library(self):
        self.save('library-all', from_discovery='1')
        poem = Poem.objects.get(owner=self.user)
        poem.archived_at = timezone.now()
        poem.save()
        self.save('favorite:1')
        poem.refresh_from_db()
        self.assertIsNotNone(poem.archived_at)
        self.assertFalse(FavoriteVerse.objects.get(owner=self.user).verse.poem.in_library)
        self.assertEqual(self.client.get('/poems/').context['page'].paginator.count, 0)
