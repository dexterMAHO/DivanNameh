from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from poetry.models import Collection, CollectionItem, FavoriteVerse, Poem, Verse


class CollectionStudioTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user('collection-reader')
        self.client.force_login(self.user)
        self.poem = Poem.objects.create(owner=self.user, title='آواز', poet_name='حافظ')
        self.verse = Verse.objects.create(poem=self.poem, position=1, hemistich_1='شعر روی جلد', hemistich_2='مصرع دوم')
        self.favorite = FavoriteVerse.objects.create(owner=self.user, verse=self.verse)
        self.collection = Collection.objects.create(owner=self.user, name='باران', normalized_name='باران')
        self.first = CollectionItem.objects.create(collection=self.collection, poem=self.poem, position=1)
        self.second = CollectionItem.objects.create(collection=self.collection, favorite=self.favorite, position=2)

    def test_shelf_previews_counts_search_and_pagination_are_scoped_to_owner(self):
        other = get_user_model().objects.create_user('other-collector')
        Collection.objects.create(owner=other, name='دفتر خصوصی دیگری', normalized_name='دیگری')
        Collection.objects.bulk_create([Collection(owner=self.user, name=f'دفتر {i}', normalized_name=f'دفتر {i}') for i in range(13)])
        response = self.client.get(reverse('collections'), {'sort': 'size'})
        self.assertEqual(response.context['summary'], {'collections': 14, 'poems': 1, 'favorites': 1})
        self.assertEqual(len(response.context['page']), 12)
        self.assertContains(response, 'شعر روی جلد')
        self.assertNotContains(response, 'دفتر خصوصی دیگری')
        response = self.client.get(reverse('collections'), {'q': 'باران'})
        self.assertEqual(response.context['page'].paginator.count, 1)
        self.assertEqual(response.context['collections'][0].cover_items[0].poem.cover_verses[0], self.verse)

    def test_reading_desk_keeps_reordering_and_removal_without_deleting_source(self):
        url = self.collection.get_absolute_url()
        response = self.client.get(url)
        self.assertEqual(response.context['summary'], {'total': 2, 'poems': 1, 'favorites': 1})
        self.client.post(url, {'action': 'up', 'item': self.second.pk})
        self.assertEqual(list(self.collection.items.values_list('pk', flat=True)), [self.second.pk, self.first.pk])
        self.client.post(url, {'action': 'remove', 'item': self.first.pk})
        self.assertFalse(CollectionItem.objects.filter(pk=self.first.pk).exists())
        self.assertTrue(Poem.objects.filter(pk=self.poem.pk).exists())
        self.assertTrue(FavoriteVerse.objects.filter(pk=self.favorite.pk).exists())
