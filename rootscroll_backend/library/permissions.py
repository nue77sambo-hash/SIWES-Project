from rest_framework.permissions import BasePermission, SAFE_METHODS

class IsAdminOrReadOnly(BasePermission):
    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True

        return (
            request.user.is_authenticated
            and request.user.is_staff
        )

"""
I define my permission class by inheriting from BasePermission.
DRF calls the 'has_permission' method checking wether the request is permitted.
It receives the incoming HTTP request and checks if it's safe.
If the request isn't read-only, it must satisfy two conditions:
 - The user must be authenticated.
 - The user must have staff priviledges.
"""