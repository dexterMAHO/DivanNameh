from django.db.models import Count

from poetry.models import Poem

from .search import search_field, search_text


def numeric_id(value):
    value = str(value or '')
    return int(value) if value.isascii() and value.isdigit() and len(value) <= 18 else None


def choose_random_poem(owner, exclude_id=None, *, poet='', topic='', length='', recent=(), keep_id=None):
    poems = Poem.objects.filter(owner=owner, in_library=True, archived_at__isnull=True, verses__isnull=False)
    poems = poems.distinct().prefetch_related('verses', 'tags')
    if poet:
        poems = poems.alias(poet_search=search_field('poet_name')).filter(poet_search__icontains=search_text(poet))
    if topic:
        poems = poems.filter(tags__owner=owner, tags__slug=topic)
    if length == 'modern':
        poems = poems.filter(line_layout=True)
    if length in ('single', 'double', 'under15', 'over15'):
        poems = poems.filter(line_layout=False)
    if length in ('short', 'long', 'single', 'double', 'under15', 'over15'):
        poems = poems.annotate(line_count=Count('verses', distinct=True))
        bounds = {'short': {'line_count__lte': 8}, 'long': {'line_count__gt': 8},
                  'single': {'line_count': 1}, 'double': {'line_count': 2},
                  'under15': {'line_count__lt': 15}, 'over15': {'line_count__gt': 15}}
        poems = poems.filter(**bounds[length])
    if keep := numeric_id(keep_id):
        existing = poems.filter(pk=keep).first()
        if existing:
            return existing
    exclude = numeric_id(exclude_id)
    preferred = poems.exclude(pk__in={*recent, exclude}).order_by('?').first() if recent or exclude else None
    if preferred:
        return preferred
    if exclude:
        different = poems.exclude(pk=exclude).order_by('?').first()
        if different:
            return different
    return poems.order_by('?').first()


# Editorial sampling weights; every eligible poet keeps a chance to be discovered.
def poet_weight(author):
    name = search_text(author, limit=None)
    if any(search_text(part) in name for part in ('حافظ', 'سعدی', 'مولوی', 'مولانا', 'فردوسی', 'خیام')):
        return 8
    if any(search_text(part) in name for part in ('عطار', 'نظامی', 'سنایی', 'پروین اعتصامی', 'سهراب سپهری', 'فروغ', 'شاملو', 'نیما', 'اخوان ثالث', 'فریدون مشیری')):
        return 4
    return 1


def random_poet(owner, *, source='treasury', length='', topic='', exclude=''):
    import random
    from poetry.models import TreasuryEntry
    from poetry.treasury_views import line_work_query
    authors = set()
    if source != 'library':
        works = TreasuryEntry.objects.filter(book__publishes_text=True, kind='work', reading_count__gt=0)
        if length == 'modern':
            works = works.filter(line_work_query())
        elif length in ('single', 'double', 'under15', 'over15'):
            bounds = {'single': {'reading_count': 1}, 'double': {'reading_count': 2},
                      'under15': {'reading_count__lt': 15}, 'over15': {'reading_count__gt': 15}}
            works = works.exclude(line_work_query()).filter(**bounds[length])
        authors.update(works.order_by().values_list('book__author', flat=True).distinct())
    if source != 'treasury' and owner.is_authenticated:
        poems = Poem.objects.filter(owner=owner, in_library=True, archived_at__isnull=True, verses__isnull=False)
        if topic:
            poems = poems.filter(tags__owner=owner, tags__slug=topic)
        if length == 'modern':
            poems = poems.filter(line_layout=True)
        elif length in ('single', 'double', 'under15', 'over15'):
            poems = poems.filter(line_layout=False).annotate(line_count=Count('verses', distinct=True))
            bounds = {'single': {'line_count': 1}, 'double': {'line_count': 2},
                      'under15': {'line_count__lt': 15}, 'over15': {'line_count__gt': 15}}
            poems = poems.filter(**bounds[length])
        authors.update(poems.order_by().values_list('poet_name', flat=True).distinct())
    authors.discard('')
    if len(authors) > 1:
        authors.discard(exclude)
    names = sorted(authors)
    return random.choices(names, weights=[poet_weight(name) for name in names], k=1)[0] if names else ''
