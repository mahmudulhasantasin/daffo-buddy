"""FSM states for the file upload wizard."""
from aiogram.fsm.state import State, StatesGroup


class UploadWizard(StatesGroup):
    waiting_for_course_selection = State()   # show existing courses + "new" option
    waiting_for_new_course_code  = State()   # user typing new course code
    waiting_for_new_course_name  = State()   # user typing new course name
    waiting_for_exam_type        = State()   # midterm / final / both / quiz / other
    waiting_for_file_category    = State()   # lecture_slide / class_note / …
    waiting_for_topic            = State()   # optional freeform topic
    confirming_metadata          = State()   # show summary → Confirm or Edit


class ScreenshotWizard(StatesGroup):
    waiting_for_image = State()    # next photo / image document -> quick screenshot
    choosing_duration = State()    # 1h / 6h / 24h / permanent buttons


class BatchUploadWizard(StatesGroup):
    waiting_for_course_selection = State()   # choose or create course
    waiting_for_new_course_code  = State()   # new course code
    waiting_for_new_course_name  = State()   # new course name
    waiting_for_exam_type        = State()   # exam type
    waiting_for_file_category    = State()   # default category
    collecting_files             = State()   # actively receiving files (direct or forwarded)
