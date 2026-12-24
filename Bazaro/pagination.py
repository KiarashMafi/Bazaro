from rest_framework.pagination import PageNumberPagination


class BazaroPagination(PageNumberPagination):
    """Page-number pagination with a bounded, client-selectable page size."""

    page_size = 10
    page_size_query_param = 'page_size'
    max_page_size = 100
