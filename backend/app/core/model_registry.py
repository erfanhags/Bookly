# Central model registry
# Importing these modules registers all SQLAlchemy models in Base.metadata.

from app.modules.users.models import User
from app.modules.categories.models import Category
from app.modules.businesses.models import Business
from app.modules.memberships.models import BusinessMembership
from app.modules.branches.models import Branch
from app.modules.services.models import Service
from app.modules.services.assignments import BranchService, EmployeeService
from app.modules.employees.models import Employee
from app.modules.employees.branches import EmployeeBranch
from app.modules.schedules.models import (
    BranchWorkingHours,
    EmployeeWorkingHours,
    TimeOff,
)
from app.modules.bookings.models import Booking, BookingItem
from app.modules.payments.models import Payment
from app.modules.notifications.models import Notification
from app.modules.reviews.models import Review
