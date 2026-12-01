from ...core.base_repo import BaseRepo
from ...model import Role


class RoleRepo(BaseRepo):

    OWNER = "owner"
    MANAGER = "manager"
    STAFF = "staff"

    OWNER_MANAGER = (
        OWNER,
        MANAGER,
    )

    OWNER_STAFF = (
        OWNER,
        STAFF,
    )

    ALL_ROLES = (
        OWNER,
        MANAGER,
        STAFF
    )

    @property
    def model(self):
        return Role






