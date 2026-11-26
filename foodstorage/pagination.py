from django.core.paginator import Paginator


def paginate(request, queryset):
    page = Paginator(queryset, 10).get_page(request.GET.get("page"))
    parameters = request.GET.copy()
    parameters.pop("page", None)
    return {"page_obj": page, "page_query": parameters.urlencode()}
