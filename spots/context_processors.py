from django.conf import settings


def branding(request):
    """Makes `brand` (names and wording from settings.BRANDING) available in every template."""
    brand = dict(settings.BRANDING)
    brand["hero_first"] = brand["hero_words"].split(",")[0].strip()
    return {"brand": brand}
