"""Offline interaction checks for the paired local viewer."""
import argparse
import json
import struct
from pathlib import Path
from garage import button,field,ready,slide,select_file,result,sync_playwright,expect

def header(glb):
    assert glb[:4]==b"glTF"
    assert struct.unpack_from("<I",glb,8)[0]==len(glb)
    return json.loads(glb[20:20+struct.unpack_from("<I",glb,12)[0]])

def no_overflow(page):
    widths=page.evaluate("""() => ['body','#nav','#inspector','.top'].map(k=>{
        const n=document.querySelector(k);
        return [k,n.clientWidth,n.scrollWidth];
    })""")
    assert all(w+2>=s for k,w,s in widths),widths

def check(page,shot):
    ready(page,"riviera")
    button(page,"Inspect L67 engine").click()
    ready(page,"series")
    no_overflow(page)
    shot("engine-67")
    # A click resolves a real packed surface, with the ruler taking priority.
    canvas=page.locator("#surface canvas")
    canvas.click()
    part=field(page,"Inspect engine part")
    assert part.input_value()
    button(page,"Clear").click()
    page.locator("#ruler").click()
    canvas.click()
    assert not part.input_value()
    page.locator("#ruler").click()
    field(page,"Supercharger drive").select_option("28")
    field(page,"Engine system").select_option("drive")
    assert part.locator('option[value="pulley28"]').count()==1
    assert not part.locator('option[value="pulley38"]').count()
    part.select_option("pulley28")
    button(page,"Isolate").click()
    page.locator("summary").filter(has_text="Use in Blender").click()
    old=result(page,"Download visible GLB")
    data=header(old)
    assert data["asset"]["extras"]["pulleyStudyInches"]==2.8
    assert [n["extras"]["part"] for n in data["nodes"] if "extras" in n]==["pulley28"]
    slide(page,"Separate parts",51)
    expect(page.locator("#ruler")).to_be_disabled()
    assert result(page,"Download visible GLB")==old
    button(page,"Reassemble").click()
    expect(page.locator("#ruler")).to_be_enabled()
    button(page,"Reset").click()
    print("3D part picking, ruler priority, pulley selection and assembled face geometry passed.",flush=True)
    field(page,"Find engine part").fill("lead 3 front")
    page.locator(".engineMatches button").filter(has_text="Lead 3").first.click()
    expect(part).to_have_value("wire3")
    button(page,"Connected").click()
    expect(page.locator("#overlay")).to_contain_text("tower 3")
    shot("engine-lead")
    button(page,"Isolate").click()
    original=result(page,"Download visible GLB")
    button(page,"Try another route").click()
    def offset(v):
        field(page,"Delta X mm").fill(v)
        field(page,"Delta X mm").press("Enter")
    offset("19.5")
    field(page,"Outer diameter mm").fill("8.5")
    field(page,"Outer diameter mm").press("Enter")
    draft=result(page,"Save route")
    recipe=json.loads(draft)
    assert recipe["changes"][0]["deltaMM"]==[19.5,0,0] and recipe["odMM"]==8.5
    assert recipe["engine"]=="L67" and recipe["id"]=="wire3"
    candidate=result(page,"Export route GLB")
    assert header(candidate)["nodes"][1]["extras"]["odMM"]==8.5
    field(page,"Show stock path").uncheck()
    assert original==result(page,"Download reference GLB")
    field(page,"Show stock path").check()
    field(page,"Delta X mm").scroll_into_view_if_needed()
    shot("engine-route")
    button(page,"Undo point").click()
    assert not json.loads(result(page,"Save route"))["changes"]
    select_file(page,"Open route",draft)
    assert result(page,"Export route GLB")==candidate
    select_file(page,"Open route",json.dumps({**recipe,"engine":"L36"}).encode())
    expect(page.locator("#dialogContent")).to_contain_text("engine and part")
    button(page,"Go back").click()
    assert result(page,"Save route")==draft
    page.locator(".privateRoute").get_by_role("button",name="Close",exact=True).click()
    assert original==result(page,"Download visible GLB")
    print("Search, trace, isolated GLB, route draft, rejection, local reopen and stock preservation passed.",flush=True)
    button(page,"Reset").click()
    button(page,"Riviera bay").click()
    field(page,"Engine system").select_option("gearbox")
    revised=bool(part.locator('option[value="mainCase"]').count())
    systems=field(page,"Engine system")
    if revised:
        assert part.locator('option[value="cvRightL67"]').count()
        assert not part.locator('option[value="cvRightL36"]').count()
        expect(page.locator("#subtitle")).to_contain_text("MN7")
        systems.select_option("gearcase")
        shot("case-mn7")
        systems.select_option("outputs")
        shot("housing-mn7")
        part.select_option("extensionL67")
        button(page,"Connected").click()
        if not button(page,"Save sources and paths").is_visible():
            page.locator("summary").filter(has_text="Use in Blender").click()
        ref=json.loads(result(page,"Save sources and paths"))
        assert ref["transmission"]["rpo"]=="MN7"
        assert ref["transmission"]["extension"]=="24205593"
        assert {"caseRing","caseBrace","extensionBolts","speedSensor"}<=ref["components"].keys()
        assert "extensionL36" not in ref["components"]
        page.locator("summary").filter(has_text="Use in Blender").click()
        button(page,"Clear").click()
        systems.select_option("atControls")
        shot("shift-controls")
        systems.select_option("rotary")
        shot("chain-mn7")
        systems.select_option("shaft")
        shot("axles-mn7")
        systems.select_option("gearbox")
    else:
        assert part.locator('option[value="hdCase"]').count()
    button(page,"L36 · NA").click()
    expect(page.locator("#subject")).to_contain_text("L36")
    expect(field(page,"Supercharger drive")).to_have_count(0)
    assert not part.locator('option[value="hdCase"]').count()
    if revised:
        expect(page.locator("#subtitle")).to_contain_text("MN3")
        assert part.locator('option[value="cvRightL36"]').count()
        assert not part.locator('option[value="cvRightL67"]').count()
        systems.select_option("outputs")
        shot("housing-mn3")
        systems.select_option("gearcase")
        shot("case-mn3")
        systems.select_option("all")
    assert part.locator('option[value="upperL36"]').count()
    page.locator("#dock").get_by_role("button",name="Engine",exact=True).click()
    field(page,"Engine cover").check()
    shot("engine-36-cover")
    field(page,"Engine cover").uncheck()
    shot("engine-36")
    for width in (1210,1025,920,800,390,320):
        page.set_viewport_size({"width":width,"height":844})
        no_overflow(page)
        if width==390:shot("engine-phone")
    page.set_viewport_size({"width":1440,"height":900})
    button(page,"Garage").click()
    ready(page,"riviera")
    expect(page.locator("#subtitle")).to_contain_text("L67")
    field(page,"Trim").select_option(label="Base")
    ready(page,"riviera")
    expect(page.locator("#subtitle")).to_contain_text("L36")
    expect(page.locator("#subtitle")).to_contain_text("MN3" if revised else "Transmission omitted")
    page.locator("#view").select_option("hoodDetail")
    slide(page,"Open hood",100)
    shot("bay-36")
    button(page,"Body study").click()
    field(page,"Isolate part").select_option("cover")
    ready(page,"riviera")
    page.locator("summary").filter(has_text="Use in Blender").click()
    data=header(result(page,"Export visible parts · GLB"))
    assert data["asset"]["extras"]["referenceEngine"]=="L36"
    if revised:
        assert data["asset"]["extras"]["referenceTransmission"]["rpo"]=="MN3"
    assert [n["extras"]["part"] for n in data["nodes"] if "extras" in n]==["coverL36"]
    if revised:
        field(page,"Isolate part").select_option("axles")
        ready(page,"riviera")
        data=header(result(page,"Export visible parts · GLB"))
        assert {n["extras"]["part"] for n in data["nodes"] if "extras" in n}=={"cvLeft","cvRightL36"}
        field(page,"Isolate part").select_option("transmission")
        ready(page,"riviera")
        shot("body-mn3")
    print("Both installations, offline export, responsive layout and engine selection passed.",flush=True)

def run(target,output=None):
    errors=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(args=["--enable-unsafe-swiftshader"])
        page=browser.new_page(offline=True,viewport={"width":1440,"height":900})
        page.set_default_timeout(90000)
        page.on("pageerror",lambda e:errors.append(str(e)))
        def shot(name):
            if output:
                output.mkdir(parents=True,exist_ok=True)
                page.screenshot(path=output/(name+".jpg"),quality=95)
        try:
            page.goto(target.resolve(strict=True).as_uri())
            check(page,shot)
        except Exception:
            shot("investigate")
            raise
        finally:
            browser.close()
        assert not errors,errors

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html",type=Path)
    parser.add_argument("--shots",type=Path)
    args=parser.parse_args()
    run(args.html,args.shots)
