"""Instructor view: Branches, Tracks, Links, Courses, and Topics using dialogs."""

from __future__ import annotations

import streamlit as st

import db
from views import dynamic, ui


# ==================== DIALOGS ====================

@st.dialog("Add Branch")
def _dlg_add_branch() -> None:
    with st.form("dlg_add_branch_form"):
        name = st.text_input("Branch Name", max_chars=100)
        location = st.text_input("Location", max_chars=200)
        if st.form_submit_button("Save Branch", type="primary", use_container_width=True):
            if not name.strip() or not location.strip():
                st.error("Branch name and location are required.")
            else:
                try:
                    db.insert_branch(name.strip(), location.strip())
                    ui.flash_success(f"Branch '{name.strip()}' added.")
                    st.rerun()
                except Exception as exc:
                    st.error(db.format_db_error(exc))


@st.dialog("Edit Branch")
def _dlg_edit_branch(branch: dict) -> None:
    with st.form(f"dlg_edit_branch_form_{branch['BranchID']}"):
        new_name = st.text_input("Branch Name", value=branch["BranchName"], max_chars=100)
        new_loc = st.text_input("Location", value=branch["Location"], max_chars=200)
        if st.form_submit_button("Save Changes", type="primary", use_container_width=True):
            if not new_name.strip() or not new_loc.strip():
                st.error("Branch name and location are required.")
            else:
                try:
                    db.update_branch(int(branch["BranchID"]), new_name.strip(), new_loc.strip())
                    ui.flash_success(f"Branch '{new_name.strip()}' updated.")
                    st.rerun()
                except Exception as exc:
                    st.error(db.format_db_error(exc))


@st.dialog("Delete Branch")
def _dlg_delete_branch(branch: dict) -> None:
    st.warning(f"Are you sure you want to delete branch **{branch['BranchName']}**?")
    confirm = st.checkbox("Yes, delete this branch permanently.")
    if st.button("Delete Branch", type="primary", use_container_width=True):
        if not confirm:
            st.warning("Please check the confirmation box first.")
        else:
            try:
                db.delete_branch(int(branch["BranchID"]))
                ui.flash_success(f"Branch '{branch['BranchName']}' deleted.")
                st.rerun()
            except Exception as exc:
                st.error(db.format_db_error(exc))


@st.dialog("Add Track")
def _dlg_add_track() -> None:
    with st.form("dlg_add_track_form"):
        name = st.text_input("Track Name", max_chars=100)
        desc = st.text_area("Description (optional)", max_chars=500)
        if st.form_submit_button("Save Track", type="primary", use_container_width=True):
            if not name.strip():
                st.error("Track name is required.")
            else:
                try:
                    db.insert_track(name.strip(), desc)
                    ui.flash_success(f"Track '{name.strip()}' added.")
                    st.rerun()
                except Exception as exc:
                    st.error(db.format_db_error(exc))


@st.dialog("Edit Track")
def _dlg_edit_track(track: dict) -> None:
    with st.form(f"dlg_edit_track_form_{track['TrackID']}"):
        new_name = st.text_input("Track Name", value=track["TrackName"], max_chars=100)
        new_desc = st.text_area(
            "Description (optional)", value=track["TrackDescription"] or "", max_chars=500
        )
        if st.form_submit_button("Save Changes", type="primary", use_container_width=True):
            if not new_name.strip():
                st.error("Track name is required.")
            else:
                try:
                    db.update_track(int(track["TrackID"]), new_name.strip(), new_desc)
                    ui.flash_success(f"Track '{new_name.strip()}' updated.")
                    st.rerun()
                except Exception as exc:
                    st.error(db.format_db_error(exc))


@st.dialog("Delete Track")
def _dlg_delete_track(track: dict) -> None:
    st.warning(f"Are you sure you want to delete track **{track['TrackName']}**?")
    confirm = st.checkbox("Yes, delete this track permanently.")
    if st.button("Delete Track", type="primary", use_container_width=True):
        if not confirm:
            st.warning("Please check the confirmation box first.")
        else:
            try:
                db.delete_track(int(track["TrackID"]))
                ui.flash_success(f"Track '{track['TrackName']}' deleted.")
                st.rerun()
            except Exception as exc:
                st.error(db.format_db_error(exc))


@st.dialog("Link Branch & Track")
def _dlg_link_bt(branches: list[dict], tracks: list[dict]) -> None:
    b_map = {b["BranchID"]: b["BranchName"] for b in branches}
    t_map = {t["TrackID"]: t["TrackName"] for t in tracks}
    with st.form("dlg_link_bt_form"):
        bid = st.selectbox("Branch", list(b_map.keys()), format_func=lambda x: b_map[x])
        tid = st.selectbox("Track", list(t_map.keys()), format_func=lambda x: t_map[x])
        if st.form_submit_button("Create Link", type="primary", use_container_width=True):
            try:
                db.link_branch_track(bid, tid)
                ui.flash_success(f"Linked '{b_map[bid]}' with '{t_map[tid]}'.")
                st.rerun()
            except Exception as exc:
                st.error(db.format_db_error(exc))


@st.dialog("Remove Branch–Track Link")
def _dlg_unlink_bt(link: dict) -> None:
    st.warning(
        f"Remove the link between **{link['BranchName']}** and **{link['TrackName']}**?"
    )
    confirm = st.checkbox("Yes, remove this link.")
    if st.button("Remove Link", type="primary", use_container_width=True):
        if not confirm:
            st.warning("Please check the confirmation box first.")
        else:
            try:
                db.unlink_branch_track(int(link["BranchID"]), int(link["TrackID"]))
                ui.flash_success("Branch–track link removed.")
                st.rerun()
            except Exception as exc:
                st.error(db.format_db_error(exc))


@st.dialog("Add Course")
def _dlg_add_course() -> None:
    with st.form("dlg_add_course_form"):
        name = st.text_input("Course Name", max_chars=100)
        desc = st.text_area("Description (optional)", max_chars=500)
        if st.form_submit_button("Save Course", type="primary", use_container_width=True):
            if not name.strip():
                st.error("Course name is required.")
            else:
                try:
                    db.insert_course(name.strip(), desc)
                    ui.flash_success(f"Course '{name.strip()}' added.")
                    st.rerun()
                except Exception as exc:
                    st.error(db.format_db_error(exc))


@st.dialog("Edit Course")
def _dlg_edit_course(course: dict) -> None:
    with st.form(f"dlg_edit_course_form_{course['CourseID']}"):
        new_name = st.text_input("Course Name", value=course["CourseName"], max_chars=100)
        new_desc = st.text_area(
            "Description (optional)", value=course["CourseDescription"] or "", max_chars=500
        )
        if st.form_submit_button("Save Changes", type="primary", use_container_width=True):
            if not new_name.strip():
                st.error("Course name is required.")
            else:
                try:
                    db.update_course(int(course["CourseID"]), new_name.strip(), new_desc)
                    ui.flash_success(f"Course '{new_name.strip()}' updated.")
                    st.rerun()
                except Exception as exc:
                    st.error(db.format_db_error(exc))


@st.dialog("Delete Course")
def _dlg_delete_course(course: dict) -> None:
    st.warning(f"Are you sure you want to delete course **{course['CourseName']}**?")
    confirm = st.checkbox("Yes, delete this course permanently.")
    if st.button("Delete Course", type="primary", use_container_width=True):
        if not confirm:
            st.warning("Please check the confirmation box first.")
        else:
            try:
                db.delete_course(int(course["CourseID"]))
                ui.flash_success(f"Course '{course['CourseName']}' deleted.")
                st.rerun()
            except Exception as exc:
                st.error(db.format_db_error(exc))


@st.dialog("Link Track & Course")
def _dlg_link_tc(tracks: list[dict], courses: list[dict]) -> None:
    t_map = {t["TrackID"]: t["TrackName"] for t in tracks}
    c_map = {c["CourseID"]: c["CourseName"] for c in courses}
    with st.form("dlg_link_tc_form"):
        tid = st.selectbox("Track", list(t_map.keys()), format_func=lambda x: t_map[x])
        cid = st.selectbox("Course", list(c_map.keys()), format_func=lambda x: c_map[x])
        if st.form_submit_button("Create Link", type="primary", use_container_width=True):
            try:
                db.link_track_course(tid, cid)
                ui.flash_success(f"Linked '{t_map[tid]}' with '{c_map[cid]}'.")
                st.rerun()
            except Exception as exc:
                st.error(db.format_db_error(exc))


@st.dialog("Remove Track–Course Link")
def _dlg_unlink_tc(link: dict) -> None:
    st.warning(
        f"Remove the link between **{link['TrackName']}** and **{link['CourseName']}**?"
    )
    confirm = st.checkbox("Yes, remove this link.")
    if st.button("Remove Link", type="primary", use_container_width=True):
        if not confirm:
            st.warning("Please check the confirmation box first.")
        else:
            try:
                db.unlink_track_course(int(link["TrackID"]), int(link["CourseID"]))
                ui.flash_success("Track–course link removed.")
                st.rerun()
            except Exception as exc:
                st.error(db.format_db_error(exc))


@st.dialog("Add Topic")
def _dlg_add_topic(course_id: int, course_name: str, next_num: int) -> None:
    st.caption(f"Course: **{course_name}**")
    with st.form("dlg_add_topic_form"):
        tnum = st.number_input("Topic Number", min_value=1, value=next_num, step=1)
        tname = st.text_input("Topic Name", max_chars=100)
        if st.form_submit_button("Save Topic", type="primary", use_container_width=True):
            if not tname.strip():
                st.error("Topic name is required.")
            else:
                try:
                    db.insert_topic(course_id, int(tnum), tname.strip())
                    ui.flash_success(f"Topic #{int(tnum)} '{tname.strip()}' added.")
                    st.rerun()
                except Exception as exc:
                    st.error(db.format_db_error(exc))


@st.dialog("Edit Topic")
def _dlg_edit_topic(topic: dict) -> None:
    st.caption(f"Course: **{topic['CourseName']}** · Topic **#{topic['TopicNumber']}**")
    with st.form(f"dlg_edit_topic_{topic['CourseID']}_{topic['TopicNumber']}"):
        new_name = st.text_input("Topic Name", value=topic["TopicName"], max_chars=100)
        if st.form_submit_button("Save Changes", type="primary", use_container_width=True):
            if not new_name.strip():
                st.error("Topic name is required.")
            else:
                try:
                    db.update_topic(int(topic["CourseID"]), int(topic["TopicNumber"]), new_name.strip())
                    ui.flash_success(f"Topic #{topic['TopicNumber']} updated.")
                    st.rerun()
                except Exception as exc:
                    st.error(db.format_db_error(exc))


@st.dialog("Delete Topic")
def _dlg_delete_topic(topic: dict) -> None:
    st.warning(
        f"Delete topic **#{topic['TopicNumber']} — {topic['TopicName']}** from **{topic['CourseName']}**?"
    )
    confirm = st.checkbox("Yes, delete this topic permanently.")
    if st.button("Delete Topic", type="primary", use_container_width=True):
        if not confirm:
            st.warning("Please check the confirmation box first.")
        else:
            try:
                db.delete_topic(int(topic["CourseID"]), int(topic["TopicNumber"]))
                ui.flash_success(f"Topic #{topic['TopicNumber']} deleted.")
                st.rerun()
            except Exception as exc:
                st.error(db.format_db_error(exc))


# ==================== TABS ====================

def _tab_branches() -> None:
    try:
        branches = db.get_all_branches()
    except Exception as exc:
        st.error(db.format_db_error(exc))
        return

    top1, top2 = st.columns([3, 1], vertical_alignment="bottom")
    search = top1.text_input(
        "Search branches",
        placeholder="Name or location...",
        icon=":material/search:",
        key="search_branches",
    )
    if top2.button("Add Branch", type="primary", icon=":material/add:", use_container_width=True):
        _dlg_add_branch()

    filtered = ui.filter_rows(branches, search, ["BranchName", "Location"])
    if filtered:
        st.dataframe(filtered, use_container_width=True, hide_index=True)
        b_map = {b["BranchID"]: b for b in filtered}
        c1, c2, c3 = st.columns([2.5, 1, 1], vertical_alignment="bottom")
        sel_id = c1.selectbox(
            "Select branch to manage",
            options=list(b_map.keys()),
            format_func=lambda bid: f"{b_map[bid]['BranchName']} (ID: {bid})",
            key="sel_branch_mgr",
        )
        if c2.button("Edit", icon=":material/edit:", key="btn_edit_branch", use_container_width=True):
            _dlg_edit_branch(b_map[sel_id])
        if c3.button("Delete", icon=":material/delete:", key="btn_del_branch", use_container_width=True):
            _dlg_delete_branch(b_map[sel_id])
    elif branches:
        ui.render_empty_state("No Matching Branches", "Try a different search keyword.")
    else:
        ui.render_empty_state("No Branches Yet", "Click Add Branch to create your first branch.")


def _tab_tracks() -> None:
    try:
        tracks = db.get_all_tracks()
    except Exception as exc:
        st.error(db.format_db_error(exc))
        return

    top1, top2 = st.columns([3, 1], vertical_alignment="bottom")
    search = top1.text_input(
        "Search tracks",
        placeholder="Name or description...",
        icon=":material/search:",
        key="search_tracks",
    )
    if top2.button("Add Track", type="primary", icon=":material/add:", use_container_width=True):
        _dlg_add_track()

    filtered = ui.filter_rows(tracks, search, ["TrackName", "TrackDescription"])
    if filtered:
        st.dataframe(filtered, use_container_width=True, hide_index=True)
        t_map = {t["TrackID"]: t for t in filtered}
        c1, c2, c3 = st.columns([2.5, 1, 1], vertical_alignment="bottom")
        sel_id = c1.selectbox(
            "Select track to manage",
            options=list(t_map.keys()),
            format_func=lambda tid: f"{t_map[tid]['TrackName']} (ID: {tid})",
            key="sel_track_mgr",
        )
        if c2.button("Edit", icon=":material/edit:", key="btn_edit_track", use_container_width=True):
            _dlg_edit_track(t_map[sel_id])
        if c3.button("Delete", icon=":material/delete:", key="btn_del_track", use_container_width=True):
            _dlg_delete_track(t_map[sel_id])
    elif tracks:
        ui.render_empty_state("No Matching Tracks", "Try a different search keyword.")
    else:
        ui.render_empty_state("No Tracks Yet", "Click Add Track to create your first track.")


def _tab_branch_tracks() -> None:
    try:
        branches = db.get_all_branches()
        tracks = db.get_all_tracks()
        links = db.get_all_branch_tracks()
    except Exception as exc:
        st.error(db.format_db_error(exc))
        return

    top1, top2 = st.columns([3, 1], vertical_alignment="bottom")
    search = top1.text_input(
        "Search branch–track links",
        placeholder="Branch or track name...",
        icon=":material/search:",
        key="search_bt",
    )
    can_link = bool(branches and tracks)
    if top2.button(
        "Link Track",
        type="primary",
        icon=":material/link:",
        disabled=not can_link,
        use_container_width=True,
    ):
        _dlg_link_bt(branches, tracks)

    filtered = ui.filter_rows(links, search, ["BranchName", "TrackName"])
    if filtered:
        st.dataframe(filtered, use_container_width=True, hide_index=True)
        link_map = {(r["BranchID"], r["TrackID"]): r for r in filtered}
        c1, c2 = st.columns([3.5, 1], vertical_alignment="bottom")
        chosen = c1.selectbox(
            "Select link to remove",
            options=list(link_map.keys()),
            format_func=lambda p: f"{link_map[p]['BranchName']} — {link_map[p]['TrackName']}",
            key="sel_bt_mgr",
        )
        if c2.button("Remove Link", icon=":material/link_off:", key="btn_del_bt", use_container_width=True):
            _dlg_unlink_bt(link_map[chosen])
    elif links:
        ui.render_empty_state("No Matching Links", "Try a different search keyword.")
    else:
        ui.render_empty_state(
            "No Branch–Track Links Yet",
            "Add at least one branch and one track, then click Link Track.",
        )


def _tab_courses() -> None:
    try:
        courses = db.get_all_courses()
    except Exception as exc:
        st.error(db.format_db_error(exc))
        return

    top1, top2 = st.columns([3, 1], vertical_alignment="bottom")
    search = top1.text_input(
        "Search courses",
        placeholder="Name or description...",
        icon=":material/search:",
        key="search_courses",
    )
    if top2.button("Add Course", type="primary", icon=":material/add:", use_container_width=True):
        _dlg_add_course()

    filtered = ui.filter_rows(courses, search, ["CourseName", "CourseDescription"])
    if filtered:
        st.dataframe(filtered, use_container_width=True, hide_index=True)
        c_map = {c["CourseID"]: c for c in filtered}
        c1, c2, c3 = st.columns([2.5, 1, 1], vertical_alignment="bottom")
        sel_id = c1.selectbox(
            "Select course to manage",
            options=list(c_map.keys()),
            format_func=lambda cid: f"{c_map[cid]['CourseName']} (ID: {cid})",
            key="sel_course_mgr",
        )
        if c2.button("Edit", icon=":material/edit:", key="btn_edit_course", use_container_width=True):
            _dlg_edit_course(c_map[sel_id])
        if c3.button("Delete", icon=":material/delete:", key="btn_del_course", use_container_width=True):
            _dlg_delete_course(c_map[sel_id])
    elif courses:
        ui.render_empty_state("No Matching Courses", "Try a different search keyword.")
    else:
        ui.render_empty_state("No Courses Yet", "Click Add Course to create your first course.")


def _tab_track_courses() -> None:
    try:
        tracks = db.get_all_tracks()
        courses = db.get_all_courses()
        links = db.get_all_track_courses()
    except Exception as exc:
        st.error(db.format_db_error(exc))
        return

    top1, top2 = st.columns([3, 1], vertical_alignment="bottom")
    search = top1.text_input(
        "Search track–course links",
        placeholder="Track or course name...",
        icon=":material/search:",
        key="search_tc",
    )
    can_link = bool(tracks and courses)
    if top2.button(
        "Link Course",
        type="primary",
        icon=":material/link:",
        disabled=not can_link,
        use_container_width=True,
    ):
        _dlg_link_tc(tracks, courses)

    filtered = ui.filter_rows(links, search, ["TrackName", "CourseName"])
    if filtered:
        st.dataframe(filtered, use_container_width=True, hide_index=True)
        link_map = {(r["TrackID"], r["CourseID"]): r for r in filtered}
        c1, c2 = st.columns([3.5, 1], vertical_alignment="bottom")
        chosen = c1.selectbox(
            "Select link to remove",
            options=list(link_map.keys()),
            format_func=lambda p: f"{link_map[p]['TrackName']} — {link_map[p]['CourseName']}",
            key="sel_tc_mgr",
        )
        if c2.button("Remove Link", icon=":material/link_off:", key="btn_del_tc", use_container_width=True):
            _dlg_unlink_tc(link_map[chosen])
    elif links:
        ui.render_empty_state("No Matching Links", "Try a different search keyword.")
    else:
        ui.render_empty_state(
            "No Track–Course Links Yet",
            "Add at least one track and one course, then click Link Course.",
        )


def _tab_topics() -> None:
    try:
        courses = db.get_all_courses()
    except Exception as exc:
        st.error(db.format_db_error(exc))
        return

    if not courses:
        ui.render_empty_state("No Courses Available", "Create a course first before adding topics.")
        return

    c_map = {c["CourseID"]: c["CourseName"] for c in courses}
    f1, f2, f3 = st.columns([1.4, 1.8, 1], vertical_alignment="bottom")
    selected_course_id = f1.selectbox(
        "Course",
        options=list(c_map.keys()),
        format_func=lambda cid: c_map[cid],
        key="topics_course",
    )
    search = f2.text_input(
        "Search topics",
        placeholder="Topic name or number...",
        icon=":material/search:",
        key="search_topics",
    )

    try:
        topics = db.get_topics_by_course(selected_course_id)
    except Exception as exc:
        st.error(db.format_db_error(exc))
        return

    next_num = max((int(t["TopicNumber"]) for t in topics), default=0) + 1
    if f3.button("Add Topic", type="primary", icon=":material/add:", use_container_width=True):
        _dlg_add_topic(selected_course_id, c_map[selected_course_id], next_num)

    filtered = ui.filter_rows(topics, search, ["TopicName", "TopicNumber"])
    if filtered:
        st.dataframe(filtered, use_container_width=True, hide_index=True)
        t_map = {t["TopicNumber"]: t for t in filtered}
        c1, c2, c3 = st.columns([2.5, 1, 1], vertical_alignment="bottom")
        sel_num = c1.selectbox(
            "Select topic to manage",
            options=list(t_map.keys()),
            format_func=lambda n: f"#{n} — {t_map[n]['TopicName']}",
            key="sel_topic_mgr",
        )
        if c2.button("Edit", icon=":material/edit:", key="btn_edit_topic", use_container_width=True):
            _dlg_edit_topic(t_map[sel_num])
        if c3.button("Delete", icon=":material/delete:", key="btn_del_topic", use_container_width=True):
            _dlg_delete_topic(t_map[sel_num])
    elif topics:
        ui.render_empty_state("No Matching Topics", "Try a different search keyword.")
    else:
        ui.render_empty_state(
            "No Topics Yet",
            f"Click Add Topic to add the first topic for {c_map[selected_course_id]}.",
        )


def render() -> None:
    ui.show_flashes()
    dynamic.render_animated_banner(
        eyebrow="Administration",
        title="Structure & Courses",
        subtitle="Manage branches, tracks, courses, topics, and their relationships.",
        is_dark=ui.is_dark_mode(),
        badge_text="Organization",
    )
    tabs = st.tabs([
        ":material/location_city: Branches",
        ":material/route: Tracks",
        ":material/hub: Branch–Track Links",
        ":material/menu_book: Courses",
        ":material/link: Track–Course Links",
        ":material/topic: Topics",
    ])
    with tabs[0]:
        _tab_branches()
    with tabs[1]:
        _tab_tracks()
    with tabs[2]:
        _tab_branch_tracks()
    with tabs[3]:
        _tab_courses()
    with tabs[4]:
        _tab_track_courses()
    with tabs[5]:
        _tab_topics()
