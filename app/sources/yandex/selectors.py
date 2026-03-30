SEARCH_INPUT = 'input'
SEARCH_RESULTS_LINKS = 'a[href*="/org/"]'
RESULTS_SCROLL_CONTAINER = '[class*="scroll__container"]'

ORG_NAME_CANDIDATES = [
    'h1',
    '[class*="orgpage-header-view__header"]',
    '[class*="business-card-title-view__title"]',
]

ADDRESS_CANDIDATES = [
    '[class*="business-contacts-view__address-link"]',
    '[class*="orgpage-header-view__address"]',
    '[class*="card-contacts-view__address"]',
]

PHONE_CANDIDATES = [
    '[class*="card-phones-view__number"]',
    '[class*="business-contacts-view__phone-number"]',
    'a[href^="tel:"]',
]

WEBSITE_CANDIDATES = [
    '[class*="business-urls-view__text"]',
    'a[href^="http"]',
]

RATING_TEXT_CANDIDATES = [
    '[class*="business-rating-badge-view__rating-text"]',
    '[class*="business-rating-badge-view"]',
    '[class*="rating-badge-view"]',
]

REVIEWS_LINK_CANDIDATES = [
    'a[href*="/reviews"]',
]

SCHEDULE_STATUS_CANDIDATES = [
    '[class*="business-working-status-view"]',
    '[class*="card-business-hours-view"]',
    '[class*="business-hours-view"]',
]

SCHEDULE_EXPAND_CANDIDATES = [
    '[class*="business-working-status-view"]',
    '[class*="card-business-hours-view"]',
    '[class*="business-hours-view"]',
    '[class*="business-working-intervals-view"]',
]

WORKING_INTERVALS_ROOT = '.business-working-intervals-view'
WORKING_INTERVALS_ITEMS = '.business-working-intervals-view__item'
WORKING_INTERVAL_DAY = '.business-working-intervals-view__day'
WORKING_INTERVAL_VALUE = '.business-working-intervals-view__interval'

COORDINATE_LINK_CANDIDATES = [
    'a[href*="retpath="]',
    'a[href*="ll="]',
    'a[href*="/tune/"]',
]