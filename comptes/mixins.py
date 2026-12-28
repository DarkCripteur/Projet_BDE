from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin


class AdminRequisMixin(LoginRequiredMixin, UserPassesTestMixin):
    def test_func(self):
        u = self.request.user
        return u.is_superuser or u.role == "admin"