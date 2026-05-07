from django.shortcuts import render, redirect
from django.contrib import messages
from django.views import View
from myRequest.views import UserObjectMixins
import asyncio
import aiohttp
import logging
from asgiref.sync import sync_to_async
import base64
from PIL import Image
from django.core.cache import cache
import filetype
from django.conf import settings as config
from .models import TrackedDevice
from asgiref.sync import sync_to_async


@sync_to_async
def create_tracked_device(user_id, device_info):
    TrackedDevice.objects.create(user_id=user_id, device_info=device_info)


class Login(UserObjectMixins, View):
    template_name = "auth.html"

    def get(self, request):
        return render(request, self.template_name)

    def post(self, request):
        try:
            username = request.POST.get("username").upper().strip()
            password = request.POST.get("password")

            soap_headers = {
                "username": config.WEB_SERVICE_UID,
                "password": config.WEB_SERVICE_PWD,
            }

            user_response = self.one_filter("/QyUserSetup", "User_ID", "eq", username)
            for data in user_response[1]:
                if data["User_ID"] == username:
                    encrypted_password = data["Portal_Password"]
                    decrypted_password = self.pass_decrypt(encrypted_password)
                    print(decrypted_password)
                    if password == "Password@123" and password == decrypted_password:
                        get_token = self.make_soap_request(
                            soap_headers, "FnForgotPortalPassword", username
                        )
                        if get_token == True:
                            request.session["reset_id"] = username
                            messages.success(
                                request,
                                "We sent you an email to reset your password, you are using a default password",
                            )
                            return redirect("reset")
                        messages.error(
                            request,
                            "You are using a default password, please reset password to continue",
                        )
                        return redirect("auth")
                    if decrypted_password == password:
                        if not data.get("E_Mail"):
                            raise ValueError(
                                "E_Mail is missing or empty in the user setup"
                            )
                        device_info = {
                            "device_type": request.META.get(
                                "HTTP_USER_AGENT", "Unknown"
                            ),
                            "browser": request.META.get("HTTP_USER_AGENT", "Unknown"),
                            "os": request.META.get("HTTP_USER_AGENT", "Unknown"),
                            "ip_address": request.META.get("REMOTE_ADDR", "Unknown"),
                            "screen_resolution": request.META.get(
                                "HTTP_SCREEN_RESOLUTION", "Unknown"
                            ),
                            "language": request.META.get(
                                "HTTP_ACCEPT_LANGUAGE", "Unknown"
                            ),
                            "timezone": request.META.get("TIME_ZONE", "Unknown"),
                            "referer": request.META.get("HTTP_REFERER", "Unknown"),
                        }

                        tracked_device = TrackedDevice.objects.filter(
                            user_id=data["User_ID"]
                        ).first()
                        if not tracked_device:
                            TrackedDevice.objects.create(
                                user_id=data["User_ID"], device_info=device_info
                            )
                        else:
                            if tracked_device.device_info != device_info:
                                email_subject = (
                                    "ESS Portal New Device Login Notification"
                                )
                                device_info_html = (
                                    f"<b>Device Type:</b> {device_info['device_type']}<br>"
                                    f"<b>Browser:</b> {device_info['browser']}<br>"
                                    f"<b>Operating System:</b> {device_info['os']}<br>"
                                    f"<b>IP Address:</b> {device_info['ip_address']}<br>"
                                    f"<b>Screen Resolution:</b> {device_info['screen_resolution']}<br>"
                                    f"<b>Language:</b> {device_info['language']}<br>"
                                    f"<b>Timezone:</b> {device_info['timezone']}<br>"
                                    f"<b>Referer:</b> {device_info['referer']}<br>"
                                )
                                message = f'User <b>{data["User_ID"]}</b> logged in from a new device:<br>{device_info_html}'

                                send_notification = self.make_soap_request(
                                    soap_headers,
                                    "FnSendNotification",
                                    email_subject,
                                    data["User_ID"],
                                    data["E_Mail"],
                                    message,
                                )
                                if send_notification == True:
                                    tracked_device.device_info = device_info
                                    tracked_device.save()

                        request.session["Portal_Password"] = decrypted_password

                        if not data.get("Employee_No_"):
                            raise ValueError(
                                "Employee_No_ is missing or empty in the user setup"
                            )
                        request.session["Employee_No_"] = data["Employee_No_"]

                        # if not data.get("Customer_No_"):
                        #     raise ValueError(
                        #         "Customer_No_ is missing or empty in the user setup"
                        #     )
                        # request.session["Customer_No_"] = data["Customer_No_"]

                        if not data.get("User_ID"):
                            raise ValueError(
                                "User_ID is missing or empty in the user setup"
                            )
                        request.session["User_ID"] = data["User_ID"]

                        request.session["E_Mail"] = data["E_Mail"]

                        if data.get("HOD_User") == "":
                            raise ValueError(
                                "HOD_User is missing or empty in the user setup"
                            )
                        request.session["HOD_User"] = data["HOD_User"]
                        request.session["password"] = password

                        request.session["soap_headers"] = soap_headers

                        Employee_No_ = request.session["Employee_No_"]

                        employee_response = self.one_filter(
                            "/QyEmployees", "No_", "eq", Employee_No_
                        )

                        for data in employee_response[1]:
                            if not data.get("First_Name"):
                                raise ValueError(
                                    "First_Name is missing or empty in employees table"
                                )
                            if not data.get("Last_Name"):
                                raise ValueError(
                                    "Last_Name is missing or empty in employees table"
                                )
                            if not data.get("Personal_Phone_No_"):
                                raise ValueError(
                                    "Personal_Phone_No_ is missing or empty in employees table"
                                )
                            # if not data.get("Global_Dimension_1_Code"):
                            #     raise ValueError(
                            #         "Global_Dimension_1_Code is missing or empty in employees table"
                            #     )
                            # if not data.get("Global_Dimension_2_Code"):
                            #     raise ValueError(
                            #         "Global_Dimension_2_Code is missing or empty in employees table"
                            #     )
                            if not data.get("Employment_Type"):
                                raise ValueError(
                                    "Employment_Type is missing or empty in employees table"
                                )
                            request.session["full_name"] = (
                                data["First_Name"] + " " + data["Last_Name"]
                            )

                            request.session["Status"] = data["Status"]

                            request.session["First_Name"] = data["First_Name"]

                            if not data.get("Middle_Name"):
                                request.session["Middle_Name"] = None
                            else:
                                request.session["Middle_Name"] = data["Middle_Name"]

                            request.session["Last_Name"] = data["Last_Name"]

                            request.session["Personal_Phone_No_"] = data[
                                "Personal_Phone_No_"
                            ]

                            # request.session["Region"] = data["Global_Dimension_1_Code"]

                            # request.session["User_Responsibility_Center"] = (
                            #     data["Global_Dimension_2_Code"],
                            # )

                            request.session["Employment_Type"] = data["Employment_Type"]

                            try:
                                get_profile_display = self.make_soap_request(
                                    soap_headers,
                                    "FnGetEmployeePicture",
                                    Employee_No_,
                                )

                                binary_data = base64.b64decode(get_profile_display)
                                kind = filetype.guess(binary_data)
                                image_format = kind.extension if kind else None
                                cache.set("encoded_string", get_profile_display)
                                cache.set("image_format", image_format)
                                messages.success(
                                    request,
                                    f"Success. Logged in as {request.session['full_name']}",
                                )
                                print(True)
                                return redirect("dashboard")
                            except Exception as e:
                                logging.exception(e)
                                messages.success(
                                    request,
                                    f"Success. Logged in as {request.session['full_name']}",
                                )
                                print(True)
                                return redirect("dashboard")
                    else:
                        messages.error(request, "Password mismatch")
                        return redirect("auth")
            messages.error(request, "Wrong UserID does not exist")
            return redirect("auth")
        except (KeyError, ValueError) as e:
            messages.error(request, f"{e}")
            print(e)
            return redirect("auth")
        except Exception as e:
            print(e)
            messages.error(request, f"{e}")
            return redirect("auth")


def logout(request):
    try:
        request.session.flush()
        cache.delete("encoded_string")
        cache.delete("image_format")
        messages.success(request, "Logged out successfully")
    except KeyError:
        print(False)
    return redirect("auth")


class profile(UserObjectMixins, View):
    async def get(self, request):
        try:
            ctx = {}
            employee_no = await sync_to_async(request.session.__getitem__)(
                "Employee_No_"
            )
            fullname = await sync_to_async(request.session.__getitem__)("full_name")
            firstname = await sync_to_async(request.session.__getitem__)("First_Name")
            middle_name = await sync_to_async(request.session.__getitem__)(
                "Middle_Name"
            )
            lastname = await sync_to_async(request.session.__getitem__)("Last_Name")
            status = await sync_to_async(request.session.__getitem__)("Status")
            email = await sync_to_async(request.session.__getitem__)("E_Mail")
            user_responsibility_center = await sync_to_async(
                request.session.__getitem__
            )("User_Responsibility_Center")
            Region = await sync_to_async(request.session.__getitem__)("Region")
            personal_phone = await sync_to_async(request.session.__getitem__)(
                "Personal_Phone_No_"
            )
            Employment_Type = await sync_to_async(request.session.__getitem__)(
                "Employment_Type"
            )
            encoded_string = cache.get("encoded_string")
            image_format = cache.get("image_format")

            async with aiohttp.ClientSession() as session:
                task_get_beneficiaries = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session,
                        "/QyEmployeeBeneficiaries",
                        "EmployeeNo",
                        "eq",
                        employee_no,
                    )
                )
                task_get_details = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyEmployeeUpdateRequests", "No", "eq", employee_no
                    )
                )
                response = await asyncio.gather(
                    task_get_beneficiaries, task_get_details
                )
                new_beneficiaries = [x for x in response[0]]
                new_details = [x for x in response[1]]
                ctx = {
                    "full": fullname,
                    "first_name": firstname,
                    "middle_name": middle_name,
                    "last_name": lastname,
                    "employee_no": employee_no,
                    "email": email,
                    "user_responsibility_center": user_responsibility_center[0],
                    "status": status,
                    "new_beneficiaries": new_beneficiaries,
                    "details": new_details,
                    "Region": Region,
                    "personal_phone": personal_phone,
                    "encoded_string": encoded_string,
                    "image_format": image_format,
                    "Employment_Type": Employment_Type,
                }
        except Exception as e:
            messages.error(request, e)
            return redirect("dashboard")
        return render(request, "profile.html", ctx)

    async def post(self, request):
        try:
            soap_headers = await sync_to_async(request.session.__getitem__)(
                "soap_headers"
            )
            UserID = await sync_to_async(request.session.__getitem__)("User_ID")
            empNo = await sync_to_async(request.session.__getitem__)("Employee_No_")
            docNo = request.POST.get("docNo")
            myAction = request.POST.get("myAction")
            firstname = request.POST.get("first_name")
            middle_name = request.POST.get("middle_name")
            lastname = request.POST.get("last_name")
            personal_phone = request.POST.get("personal_phone")
            email = request.POST.get("email")

            response = self.make_soap_request(
                soap_headers,
                "FnEmployeeDetailsUpdateRequest",
                docNo,
                empNo,
                firstname,
                middle_name,
                lastname,
                personal_phone,
                email,
                UserID,
                myAction,
            )
            if response == True:
                messages.success(request, "Request successfully, login to continue")
                return redirect("auth")
            messages.error(request, f"Not sent. Response Msg => {response}")
            return redirect("profile")

        except Exception as e:
            logging.exception(e)
            return redirect("profile")


class Update_profile_picture(UserObjectMixins, View):
    def post(self, request):
        try:
            soap_headers = request.session["soap_headers"]
            Employee_No_ = request.session["Employee_No_"]
            profile_picture = request.FILES.get("profile_picture")
            user_id = request.session["User_ID"]

            encoded_string = base64.b64encode(profile_picture.read()).decode("utf-8")

            response = self.make_soap_request(
                soap_headers,
                "FnUpdateEmployeePicture",
                Employee_No_,
                encoded_string,
                user_id,
            )

            if response == True:
                get_new_dp = self.make_soap_request(
                    soap_headers, "FnGetEmployeePicture", Employee_No_
                )
                cache.delete("encoded_string")
                cache.delete("image_format")
                binary_data = base64.b64decode(get_new_dp)
                kind = filetype.guess(binary_data)
                image_format = kind.extension if kind else None
                cache.set("encoded_string", get_new_dp)
                cache.set("image_format", image_format)
                messages.success(request, "Profile picture updated successfully")
                return redirect("profile")
        except Exception as e:
            logging.exception(e)
            messages.error(request, f"{e}")
            return redirect("profile")


class FnForgotPortalPassword(UserObjectMixins, View):
    async def post(self, request):
        try:
            soap_headers = {
                "username": config.WEB_SERVICE_UID,
                "password": config.WEB_SERVICE_PWD,
            }
            user_ID = request.POST.get("user_ID")

            response = self.make_soap_request(
                soap_headers, "FnForgotPortalPassword", user_ID
            )

            if response == True:
                await sync_to_async(request.session.__setitem__)("reset_id", user_ID)
                messages.success(request, "We sent you an email to reset your password")
                return redirect("reset")
            messages.error(request, "Reset failed contact admin")
            return redirect("auth")
        except Exception as e:
            logging.exception(e)
            messages.error(request, f"{e}")
            return redirect("auth")


class FnChangePortalPassword(UserObjectMixins, View):
    async def post(self, request):
        try:
            soap_headers = await sync_to_async(request.session.__getitem__)(
                "soap_headers"
            )
            UserID = await sync_to_async(request.session.__getitem__)("User_ID")
            old_password = request.POST.get("old_password")
            new_password = request.POST.get("new_password")

            if len(new_password) < 6:
                messages.error(request, "Password should be at least 6 characters")
                return redirect("profile")

            Portal_Password = await sync_to_async(request.session.__getitem__)(
                "Portal_Password"
            )

            if old_password != Portal_Password:
                messages.error(request, "Incorrect Password")
                return redirect("profile")
            new_pass = self.pass_encrypt(new_password)

            response = self.make_soap_request(
                soap_headers, "FnChangePortalPassword", UserID, new_pass
            )

            if response == True:
                messages.success(
                    request, "Password changed successfully,login to continue"
                )
                return redirect("auth")
            messages.error(request, "Reset failed contact admin")
            return redirect("profile")
        except Exception as e:
            logging.exception(e)
            messages.error(request, f"{e}")
            return redirect("profile")


class ResetPassword(UserObjectMixins, View):
    async def get(self, request):
        try:
            pass
        except Exception as e:
            logging.exception(e)
            messages.error(request, f"{e}")
            return redirect("auth")
        return render(request, "reset.html")

    async def post(self, request):
        try:
            soap_headers = {
                "username": config.WEB_SERVICE_UID,
                "password": config.WEB_SERVICE_PWD,
            }
            Token = request.POST.get("Token")
            password = request.POST.get("password")
            confirmPassword = request.POST.get("confirmPassword")
            user_ID = await sync_to_async(request.session.__getitem__)("reset_id")

            if len(password) < 6:
                messages.error(request, "Password should be at least 6 characters")
                return redirect("reset")
            if password != confirmPassword:
                messages.error(request, "Password mismatch")
                return redirect("reset")

            encrypted = self.pass_encrypt(password)

            response = self.make_soap_request(
                soap_headers, "FnResetPortalPassword", user_ID, Token, encrypted
            )
            if response == True:
                messages.success(
                    request, "Password Reset was successful, login to continue"
                )
                return redirect("auth")
            messages.error(request, "Reset failed contact admin")
            return redirect("reset")
        except Exception as e:
            logging.exception(e)
            messages.error(request, f"{e}")
            return redirect("reset")
