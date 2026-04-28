from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.views import View
from myRequest.views import UserObjectMixins
import aiohttp
import asyncio
from django.contrib import messages
from asgiref.sync import sync_to_async
import logging
from django.core.cache import cache
from datetime import datetime

# Create your views here.


class BudgetMemo(View, UserObjectMixins):
    async def get(self, request):
        try:
            user_id = await sync_to_async(request.session.__getitem__)("User_ID")
            full_Name = await sync_to_async(request.session.__getitem__)("full_name")
            encoded_string = cache.get("encoded_string")
            image_format = cache.get("image_format")
            ctx = {}
            async with aiohttp.ClientSession() as session:
                task = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyBudgetMemos", "CreatedBy", "eq", user_id
                    )
                )
                task2 = asyncio.ensure_future(
                    self.simple_fetch_data(session, "/QyUserSetup")
                )
                response = await asyncio.gather(task, task2)

                new_memo = [x for x in response[0] if x["Status"] == "Open"]
                pending_memo = [
                    x for x in response[0] if x["Status"] == "Pending Approval"
                ]
                released = [x for x in response[0] if x["Status"] == "Approved"]

                users = [x for x in response[1]]

                ctx = {
                    "new_memo": new_memo,
                    "pending_memo": pending_memo,
                    "released": released,
                    "full": full_Name,
                    "encoded_string": encoded_string,
                    "image_format": image_format,
                    "users": users,
                }
        except Exception as e:
            logging.exception(e)
            return redirect("dashboard")
        return render(request, "memo.html", ctx)

    async def post(self, request):
        try:
            soap_headers = await sync_to_async(request.session.__getitem__)(
                "soap_headers"
            )
            accountNo = await sync_to_async(request.session.__getitem__)("Customer_No_")
            budgetMemoNo = request.POST.get("budgetMemoNo")
            User_ID = await sync_to_async(request.session.__getitem__)("User_ID")
            addressed_to = request.POST.get("addressed_to")
            from_employee = request.POST.get("from_employee")
            subject = request.POST.get("subject")
            description = request.POST.get("description")
            myAction = request.POST.get("myAction")
            employees = request.POST.get("employees")
            boardMembers = request.POST.get("boardMembers")
            others = request.POST.get("others")
            users = request.POST.get("users")

            if not employees:
                employees = "False"

            if not boardMembers:
                boardMembers = "False"

            if not others:
                others = "False"

            response = self.make_soap_request(
                soap_headers,
                "fnBudgetMemoHeader",
                budgetMemoNo,
                accountNo,
                User_ID,
                myAction,
                addressed_to,
                from_employee,
                subject,
                description,
                eval(employees),
                eval(boardMembers),
                eval(others),
                users,
            )
            print(response)
            if response != "" and response != None and response != "0":
                messages.success(request, "added successfully")
                return redirect("MemoDetails", pk=response)
            messages.error(request, f"{response}")
            return redirect("BudgetMemo")
        except Exception as e:
            logging.exception(e)
            messages.error(request, f"{e}")
            return redirect("BudgetMemo")


class MemoDetails(View, UserObjectMixins):
    async def get(self, request, pk):
        try:
            ctx = {}
            full_Name = await sync_to_async(request.session.__getitem__)("full_name")
            encoded_string = cache.get("encoded_string")
            image_format = cache.get("image_format")

            async with aiohttp.ClientSession() as session:
                task = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyBudgetMemos", "No", "eq", pk
                    )
                )
                task_get_approvers = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyApprovalEntries", "Document_No_", "eq", pk
                    )
                )
                task_get_lines = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyBudgetMemoLines", "DocumentNo", "eq", pk
                    )
                )

                task_get_customers = asyncio.ensure_future(
                    self.simple_fetch_data(session, "/QyInternalCustomers")
                )

                task_get_expenditure = asyncio.ensure_future(
                    self.simple_fetch_data(session, "/QyReceiptsAndPaymentTypes")
                )

                task_get_Destinations = asyncio.ensure_future(
                    self.simple_fetch_data(session, "/QyDestinations")
                )

                task_get_Allowances = asyncio.ensure_future(
                    self.simple_fetch_data(session, "/QyEarnings")
                )

                task_get_employees = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QyEmployees", "Employment_Type", "eq", "Board Member"
                    )
                )

                response = await asyncio.gather(
                    task,
                    task_get_approvers,
                    task_get_lines,
                    task_get_customers,
                    task_get_expenditure,
                    task_get_Destinations,
                    task_get_Allowances,
                    task_get_employees,
                )

                advances = [x for x in response[0]]
                Approvers = [x for x in response[1]]
                lines = [
                    x
                    for x in response[2]
                    if x["Employees"] == True
                    or x["BoardMembers"] == True
                    or x["NonEmployees"] == True
                ]

                customers = [x for x in response[3]]

                expenses = [
                    expense
                    for expense in response[4]
                    if expense["Float_Imprest"] == True and expense["Type"] == "Imprest"
                ]

                Destinations = [x for x in response[5]]
                Allowances = [x for x in response[6]]
                trustees = [x for x in response[7]]

                ctx = {
                    "res": advances[0],
                    "full": full_Name,
                    "Approvers": Approvers,
                    "encoded_string": encoded_string,
                    "image_format": image_format,
                    "lines": lines,
                    "customers": customers,
                    "expenses": expenses,
                    "Destinations": Destinations,
                    "Allowances": Allowances,
                    "trustees": trustees,
                }

        except Exception as e:
            logging.exception(e)
            return redirect("BudgetMemo")
        return render(request, "memo-detail.html", ctx)

    async def post(self, request, pk):
        try:
            soap_headers = await sync_to_async(request.session.__getitem__)(
                "soap_headers"
            )
            lineNo = int(request.POST.get("lineNo"))
            payeeNo = request.POST.get("payeeNo")
            usersId = await sync_to_async(request.session.__getitem__)("User_ID")
            myAction = request.POST.get("myAction")
            requisitionType = request.POST.get("requisitionType")
            Destination = request.POST.get("Destination")
            travelDate = request.POST.get("travelDate")
            returnDate = request.POST.get("returnDate")
            amount = request.POST.get("amount")
            itemDescription = request.POST.get("itemDescription")
            quantity = request.POST.get("quantity")
            unitPrice = request.POST.get("unitPrice")
            travelAllowance = request.POST.get("travelAllowance")
            sittingAllowance = request.POST.get("sittingAllowance")
            accommodationAllowance = request.POST.get("accommodationAllowance")
            trustee = request.POST.get("trustee")
            allowanceCode = request.POST.get("allowanceCode")

            if not requisitionType:
                requisitionType = ""

            if not Destination:
                Destination = ""

            if not travelDate:
                travelDate = "0001-01-01"

            if not returnDate:
                returnDate = "0001-01-01"

            if not amount:
                amount = 0

            if not itemDescription:
                itemDescription = ""

            if not quantity:
                quantity = 0

            if not unitPrice:
                unitPrice = 0

            if not travelAllowance:
                travelAllowance = "False"

            if not sittingAllowance:
                sittingAllowance = "False"

            if not accommodationAllowance:
                accommodationAllowance = "False"

            if not allowanceCode:
                allowanceCode = ""

            if not trustee:
                trustee = ""

            response = self.make_soap_request(
                soap_headers,
                "fnBudgetMemoPayeLines",
                pk,
                lineNo,
                payeeNo,
                usersId,
                myAction,
                requisitionType,
                Destination,
                datetime.strptime(travelDate, "%Y-%m-%d").date(),
                datetime.strptime(returnDate, "%Y-%m-%d").date(),
                float(amount),
                itemDescription,
                float(quantity),
                float(unitPrice),
                allowanceCode,
                trustee,
                eval(travelAllowance),
                eval(sittingAllowance),
                eval(accommodationAllowance),
            )
            print(response)
            if response == True:
                messages.success(request, "Successfully Added")
                return redirect("MemoDetails", pk=pk)
            messages.error(request, f"{response}")
            return redirect("MemoDetails", pk=pk)
        except Exception as e:
            logging.exception(e)
            messages.error(request, f"{e}")
            return redirect("MemoDetails", pk=pk)


class submitMemo(View, UserObjectMixins):
    def post(self, request, pk):
        try:
            soap_headers = request.session["soap_headers"]
            User_ID = request.session["User_ID"]
            myAction = request.POST.get("myAction")

            response = self.make_soap_request(
                soap_headers, "fnSubmitBudgetmemoHeaderApproval", pk, User_ID, myAction
            )
            print(response)
            if response == True:
                messages.success(request, "Request sent successfully")
                return redirect("MemoDetails", pk=pk)
            messages.error(request, f"{response}")
            return redirect("MemoDetails", pk=pk)
        except Exception as e:
            logging.exception(e)
            return redirect("MemoDetails", pk=pk)


class JobGrade(View, UserObjectMixins):
    async def get(self, request):
        try:
            jobGrade = request.GET.get("jobGrade")
            async with aiohttp.ClientSession() as session:
                task_get_grades = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QySalaryScale", "Scale", "eq", jobGrade
                    )
                )

                response = await asyncio.gather(task_get_grades)
                salary_scale = [x for x in response[0]]
                return JsonResponse(salary_scale, safe=False)
        except Exception as e:
            logging.exception(e)
            return JsonResponse({"success": False, "response": str(e)}, safe=False)


class JobGradePointer(View, UserObjectMixins):
    async def get(self, request):
        try:
            jobGrade = request.GET.get("jobGrade")
            async with aiohttp.ClientSession() as session:
                task_get_grades = asyncio.ensure_future(
                    self.simple_one_filtered_data(
                        session, "/QySalaryPointers", "Salary_Scale", "eq", jobGrade
                    )
                )

                response = await asyncio.gather(task_get_grades)
                salary_scale = [x for x in response[0]]
                return JsonResponse(salary_scale, safe=False)
        except Exception as e:
            logging.exception(e)
            return JsonResponse({"success": False, "response": str(e)}, safe=False)
