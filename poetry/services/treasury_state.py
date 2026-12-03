"""Source row coverage in the current reader's library and study cards."""
from django.db.models import Prefetch
from memorization.models import MemorizationItem
from poetry.models import Poem


def treasury_state(owner, entry, rows):
    saved, memory = set(), set()
    if not owner.is_authenticated:
        return {'saved_positions': [], 'memory_positions': []}
    poems = Poem.objects.filter(owner=owner, archived_at__isnull=True,
        treasury_book_slug=entry.book.slug, treasury_entry_key=entry.key,
        treasury_edition=entry.book.dataset_digest).prefetch_related('verses', Prefetch('items',
            queryset=MemorizationItem.objects.filter(owner=owner).select_related('start_verse', 'end_verse')))
    for poem in poems:
        mapping = {}
        for verse in poem.verses.all():
            source = verse.treasury_position
            if not source and verse.position <= len(poem.treasury_positions):
                source = poem.treasury_positions[verse.position - 1]
            if source and 1 <= source <= len(rows) and tuple(rows[source - 1]) == (verse.hemistich_1, verse.hemistich_2):
                mapping[verse.position] = source
        if poem.in_library:
            saved.update(mapping.values())
        for item in poem.items.all():
            if item.scope == 'full':
                memory.update(mapping.values())
            elif item.start_verse and item.end_verse:
                memory.update(source for position, source in mapping.items()
                    if item.start_verse.position <= position <= item.end_verse.position)
    return {'saved_positions': sorted(saved), 'memory_positions': sorted(memory)}
